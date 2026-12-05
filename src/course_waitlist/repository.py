from __future__ import annotations

from .models import Learner, Offering


class InMemoryRepository:
    """Plain in-memory state for one offering. Not thread-safe by itself:
    RegistrationService serializes all access with a lock."""

    def __init__(self, offering: Offering) -> None:
        self.offering = offering
        self._learners: dict[str, Learner] = {}
        self._enrolled: list[str] = []
        self._waitlist: list[str] = []  # FIFO: index 0 is the earliest entry

    # learners
    def add_learner(self, learner: Learner) -> None:
        self._learners[learner.learner_id] = learner

    def get_learner(self, learner_id: str) -> Learner | None:
        return self._learners.get(learner_id)

    def remove_learner(self, learner_id: str) -> None:
        self._learners.pop(learner_id, None)

    # reads (return copies so callers cannot mutate state)
    def enrolled(self) -> list[str]:
        return list(self._enrolled)

    def waitlist(self) -> list[str]:
        return list(self._waitlist)

    def is_enrolled(self, learner_id: str) -> bool:
        return learner_id in self._enrolled

    def is_waitlisted(self, learner_id: str) -> bool:
        return learner_id in self._waitlist

    def seats_available(self) -> int:
        return self.offering.capacity - len(self._enrolled)

    # writes
    def add_enrollment(self, learner_id: str) -> None:
        self._enrolled.append(learner_id)

    def remove_enrollment(self, learner_id: str) -> None:
        self._enrolled.remove(learner_id)

    def add_waitlist_entry(self, learner_id: str) -> None:
        self._waitlist.append(learner_id)

    def remove_waitlist_entry(self, learner_id: str) -> None:
        self._waitlist.remove(learner_id)

    def check_invariants(self) -> None:
        """Raise AssertionError if any documented invariant is violated."""
        assert len(self._enrolled) <= self.offering.capacity, "over capacity"
        assert len(set(self._enrolled)) == len(self._enrolled), "duplicate enrollment"
        assert len(set(self._waitlist)) == len(self._waitlist), "duplicate waitlist entry"
        assert not set(self._enrolled) & set(self._waitlist), "enrolled and waitlisted overlap"
        for lid in self._enrolled:
            learner = self._learners.get(lid)
            assert learner is not None, f"enrolled learner {lid} missing"
            assert self.offering.prerequisite_ids <= learner.completed_prerequisite_ids, (
                f"enrolled learner {lid} lacks prerequisites"
            )
