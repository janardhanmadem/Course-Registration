from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


@dataclass(frozen=True)
class Offering:
    offering_id: str
    capacity: int
    prerequisite_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if self.capacity < 0:
            raise ValueError("capacity must be >= 0")


@dataclass
class Learner:
    learner_id: str
    completed_prerequisite_ids: set[str] = field(default_factory=set)


class EnrollmentStatus(str, Enum):
    ENROLLED = "ENROLLED"
    WAITLISTED = "WAITLISTED"
    ALREADY_ENROLLED = "ALREADY_ENROLLED"
    ALREADY_WAITLISTED = "ALREADY_WAITLISTED"
    PREREQUISITE_NOT_MET = "PREREQUISITE_NOT_MET"
    UNKNOWN_LEARNER = "UNKNOWN_LEARNER"
    UNKNOWN_OFFERING = "UNKNOWN_OFFERING"
    INVALID_REQUEST = "INVALID_REQUEST"


class DropStatus(str, Enum):
    DROPPED_AND_PROMOTED = "DROPPED_AND_PROMOTED"
    DROPPED_NO_ELIGIBLE_WAITLIST_CANDIDATE = "DROPPED_NO_ELIGIBLE_WAITLIST_CANDIDATE"
    NOT_ENROLLED = "NOT_ENROLLED"
    UNKNOWN_LEARNER = "UNKNOWN_LEARNER"
    UNKNOWN_OFFERING = "UNKNOWN_OFFERING"
    INVALID_REQUEST = "INVALID_REQUEST"


@dataclass(frozen=True)
class EnrollmentResult:
    status: EnrollmentStatus
    message: str
    waitlist_position: int | None = None  # 1-based, only for WAITLISTED


@dataclass(frozen=True)
class DropResult:
    status: DropStatus
    message: str
    promoted_learner_id: str | None = None


class QueryStatus(str, Enum):
    OK = "OK"
    UNKNOWN_LEARNER = "UNKNOWN_LEARNER"
    UNKNOWN_OFFERING = "UNKNOWN_OFFERING"
    INVALID_REQUEST = "INVALID_REQUEST"


class RegistrationState(str, Enum):
    ENROLLED = "ENROLLED"
    WAITLISTED = "WAITLISTED"
    NOT_REGISTERED = "NOT_REGISTERED"


@dataclass(frozen=True)
class OfferingSummary:
    """Counts only: never contains other learners' identities."""

    status: QueryStatus
    offering_id: str | None = None
    capacity: int = 0
    enrolled_count: int = 0
    seats_available: int = 0
    waitlist_count: int = 0
    prerequisite_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class EligibilityResult:
    status: QueryStatus
    eligible: bool = False
    missing_prerequisite_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class LearnerStatus:
    status: QueryStatus
    state: RegistrationState | None = None
    waitlist_position: int | None = None  # 1-based, only when WAITLISTED
