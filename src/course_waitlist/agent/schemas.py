from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Intent(str, Enum):
    CHECK_OFFERING_STATUS = "CHECK_OFFERING_STATUS"
    CHECK_ELIGIBILITY = "CHECK_ELIGIBILITY"
    REQUEST_ENROLLMENT = "REQUEST_ENROLLMENT"
    REQUEST_DROP = "REQUEST_DROP"
    CHECK_WAITLIST_STATUS = "CHECK_WAITLIST_STATUS"


WRITE_INTENTS = frozenset({Intent.REQUEST_ENROLLMENT, Intent.REQUEST_DROP})


@dataclass(frozen=True)
class TrustedContext:
    """Authenticated learner identity supplied by the application, never by chat
    text or the LLM. In this prototype it is a LOCAL DEMO STUB, not real
    authentication."""

    learner_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.learner_id, str) or not self.learner_id.strip():
            raise ValueError("trusted context requires a non-empty learner_id")


@dataclass(frozen=True)
class ParsedIntent:
    intent: Intent
    offering_id: str


class ReplyKind(str, Enum):
    PENDING_CONFIRMATION = "PENDING_CONFIRMATION"
    SUCCESS = "SUCCESS"            # Part A returned a successful outcome
    INFO = "INFO"                  # read-only answer
    REJECTED = "REJECTED"          # Part A refused (e.g. prerequisite, duplicate)
    CANCELLED = "CANCELLED"        # learner declined / stale / mismatched confirmation
    VALIDATION_FAILURE = "VALIDATION_FAILURE"  # bad input, unsupported intent, identity override
    SERVICE_FAILURE = "SERVICE_FAILURE"        # LLM unavailable or unexpected error


@dataclass(frozen=True)
class ToolResult:
    tool: str
    status: str          # the Part A status code, verbatim
    success: bool        # True only when Part A reports a successful outcome
    data: dict = field(default_factory=dict)


@dataclass(frozen=True)
class AssistantReply:
    kind: ReplyKind
    text: str
    thread_id: str | None = None   # set when PENDING_CONFIRMATION
    action_id: str | None = None   # set when PENDING_CONFIRMATION
