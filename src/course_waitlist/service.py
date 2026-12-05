from __future__ import annotations

import threading

from .models import (
    DropResult,
    DropStatus,
    EligibilityResult,
    EnrollmentResult,
    EnrollmentStatus,
    Learner,
    LearnerStatus,
    OfferingSummary,
    QueryStatus,
    RegistrationState,
)
from .repository import InMemoryRepository


def _valid_id(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


class RegistrationService:
    """Business rules for one offering. Every state-changing method validates
    first and mutates only afterwards, all under a process-local lock, so a
    rejected request never leaves partial state.

    The lock is process-local: it gives no protection across multiple
    processes or machines."""

    def __init__(self, repository: InMemoryRepository) -> None:
        self._repo = repository
        self._lock = threading.RLock()

    def _meets_prerequisites(self, learner: Learner | None) -> bool:
        # A missing learner (stale waitlist entry) is treated as ineligible.
        if learner is None:
            return False
        return self._repo.offering.prerequisite_ids <= learner.completed_prerequisite_ids

    def enroll(self, offering_id: str, learner_id: str) -> EnrollmentResult:
        E = EnrollmentStatus
        if not _valid_id(offering_id) or not _valid_id(learner_id):
            return EnrollmentResult(E.INVALID_REQUEST, "offering_id and learner_id must be non-empty strings")
        with self._lock:
            if offering_id != self._repo.offering.offering_id:
                return EnrollmentResult(E.UNKNOWN_OFFERING, f"unknown offering {offering_id!r}")
            learner = self._repo.get_learner(learner_id)
            if learner is None:
                return EnrollmentResult(E.UNKNOWN_LEARNER, f"unknown learner {learner_id!r}")
            # Precedence: duplicates are reported before prerequisites.
            if self._repo.is_enrolled(learner_id):
                return EnrollmentResult(E.ALREADY_ENROLLED, "learner is already enrolled")
            if self._repo.is_waitlisted(learner_id):
                return EnrollmentResult(E.ALREADY_WAITLISTED, "learner is already on the waitlist")
            if not self._meets_prerequisites(learner):
                missing = sorted(self._repo.offering.prerequisite_ids - learner.completed_prerequisite_ids)
                return EnrollmentResult(
                    E.PREREQUISITE_NOT_MET,
                    f"cannot enroll or join the waitlist: missing prerequisites {', '.join(missing)}",
                )
            if self._repo.seats_available() > 0:
                self._repo.add_enrollment(learner_id)
                return EnrollmentResult(E.ENROLLED, "enrolled")
            self._repo.add_waitlist_entry(learner_id)
            position = len(self._repo.waitlist())
            return EnrollmentResult(E.WAITLISTED, "offering is full; added to waitlist", position)

    def drop(self, offering_id: str, learner_id: str) -> DropResult:
        D = DropStatus
        if not _valid_id(offering_id) or not _valid_id(learner_id):
            return DropResult(D.INVALID_REQUEST, "offering_id and learner_id must be non-empty strings")
        with self._lock:
            if offering_id != self._repo.offering.offering_id:
                return DropResult(D.UNKNOWN_OFFERING, f"unknown offering {offering_id!r}")
            if self._repo.get_learner(learner_id) is None:
                return DropResult(D.UNKNOWN_LEARNER, f"unknown learner {learner_id!r}")
            if not self._repo.is_enrolled(learner_id):
                return DropResult(D.NOT_ENROLLED, "learner is not enrolled")

            self._repo.remove_enrollment(learner_id)
            # Waitlist order is preserved: ineligible entries are skipped, not removed.
            for candidate_id in self._repo.waitlist():
                if self._meets_prerequisites(self._repo.get_learner(candidate_id)):
                    self._repo.remove_waitlist_entry(candidate_id)
                    self._repo.add_enrollment(candidate_id)
                    return DropResult(D.DROPPED_AND_PROMOTED, "dropped; waitlisted learner promoted", candidate_id)
            return DropResult(
                D.DROPPED_NO_ELIGIBLE_WAITLIST_CANDIDATE,
                "dropped; no eligible waitlisted learner, seat left open",
            )

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            return {
                "offering_id": self._repo.offering.offering_id,
                "capacity": self._repo.offering.capacity,
                "enrolled": self._repo.enrolled(),
                "waitlist": self._repo.waitlist(),
                "seats_available": self._repo.seats_available(),
            }

    # ---- read-only queries (no mutation, no other learners' identities) ----

    def _check_query(self, offering_id: object, learner_id: object = "-") -> QueryStatus | None:
        if not _valid_id(offering_id) or not _valid_id(learner_id):
            return QueryStatus.INVALID_REQUEST
        if offering_id != self._repo.offering.offering_id:
            return QueryStatus.UNKNOWN_OFFERING
        return None

    def offering_summary(self, offering_id: str) -> OfferingSummary:
        with self._lock:
            bad = self._check_query(offering_id)
            if bad:
                return OfferingSummary(bad)
            o = self._repo.offering
            return OfferingSummary(
                QueryStatus.OK,
                o.offering_id,
                o.capacity,
                len(self._repo.enrolled()),
                self._repo.seats_available(),
                len(self._repo.waitlist()),
                tuple(sorted(o.prerequisite_ids)),
            )

    def check_eligibility(self, offering_id: str, learner_id: str) -> EligibilityResult:
        with self._lock:
            bad = self._check_query(offering_id, learner_id)
            if bad:
                return EligibilityResult(bad)
            learner = self._repo.get_learner(learner_id)
            if learner is None:
                return EligibilityResult(QueryStatus.UNKNOWN_LEARNER)
            missing = tuple(sorted(self._repo.offering.prerequisite_ids - learner.completed_prerequisite_ids))
            return EligibilityResult(QueryStatus.OK, not missing, missing)

    def learner_status(self, offering_id: str, learner_id: str) -> LearnerStatus:
        with self._lock:
            bad = self._check_query(offering_id, learner_id)
            if bad:
                return LearnerStatus(bad)
            if self._repo.get_learner(learner_id) is None:
                return LearnerStatus(QueryStatus.UNKNOWN_LEARNER)
            if self._repo.is_enrolled(learner_id):
                return LearnerStatus(QueryStatus.OK, RegistrationState.ENROLLED)
            if self._repo.is_waitlisted(learner_id):
                position = self._repo.waitlist().index(learner_id) + 1
                return LearnerStatus(QueryStatus.OK, RegistrationState.WAITLISTED, position)
            return LearnerStatus(QueryStatus.OK, RegistrationState.NOT_REGISTERED)
