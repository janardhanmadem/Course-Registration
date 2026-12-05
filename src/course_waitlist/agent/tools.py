from __future__ import annotations

from course_waitlist import (
    DropStatus,
    EnrollmentStatus,
    QueryStatus,
    RegistrationService,
)

from .schemas import Intent, ToolResult, TrustedContext

# Intent -> the only tool it may reach (tool allowlist).
INTENT_TOOLS: dict[Intent, str] = {
    Intent.CHECK_OFFERING_STATUS: "get_offering_status",
    Intent.CHECK_ELIGIBILITY: "check_authenticated_learner_eligibility",
    Intent.CHECK_WAITLIST_STATUS: "get_authenticated_learner_status",
    Intent.REQUEST_ENROLLMENT: "request_enrollment",
    Intent.REQUEST_DROP: "request_drop",
}

_ENROLL_OK = {EnrollmentStatus.ENROLLED, EnrollmentStatus.WAITLISTED}
_DROP_OK = {DropStatus.DROPPED_AND_PROMOTED, DropStatus.DROPPED_NO_ELIGIBLE_WAITLIST_CANDIDATE}


class AssistantTools:
    """Thin wrappers over RegistrationService. Learner identity comes only from
    the TrustedContext argument; no tool takes a learner id. No business rule is
    implemented here and the repository is never touched."""

    def __init__(self, service: RegistrationService) -> None:
        self._service = service

    def get_offering_status(self, offering_id: str) -> ToolResult:
        s = self._service.offering_summary(offering_id)
        return ToolResult("get_offering_status", s.status.value, s.status == QueryStatus.OK, {
            "capacity": s.capacity, "enrolled_count": s.enrolled_count,
            "seats_available": s.seats_available, "waitlist_count": s.waitlist_count,
            "prerequisite_ids": list(s.prerequisite_ids),
        })

    def check_authenticated_learner_eligibility(self, ctx: TrustedContext, offering_id: str) -> ToolResult:
        r = self._service.check_eligibility(offering_id, ctx.learner_id)
        return ToolResult("check_authenticated_learner_eligibility", r.status.value,
                          r.status == QueryStatus.OK,
                          {"eligible": r.eligible, "missing_prerequisite_ids": list(r.missing_prerequisite_ids)})

    def get_authenticated_learner_status(self, ctx: TrustedContext, offering_id: str) -> ToolResult:
        r = self._service.learner_status(offering_id, ctx.learner_id)
        return ToolResult("get_authenticated_learner_status", r.status.value,
                          r.status == QueryStatus.OK,
                          {"state": r.state.value if r.state else None, "waitlist_position": r.waitlist_position})

    def request_enrollment(self, ctx: TrustedContext, offering_id: str) -> ToolResult:
        r = self._service.enroll(offering_id, ctx.learner_id)
        data = {"waitlist_position": r.waitlist_position, "service_message": r.message}
        return ToolResult("request_enrollment", r.status.value, r.status in _ENROLL_OK, data)

    def request_drop(self, ctx: TrustedContext, offering_id: str) -> ToolResult:
        r = self._service.drop(offering_id, ctx.learner_id)
        # Redact: never reveal WHO was promoted, only that someone was.
        data = {"someone_promoted": r.promoted_learner_id is not None, "service_message": r.message}
        return ToolResult("request_drop", r.status.value, r.status in _DROP_OK, data)

    def run(self, intent: Intent, ctx: TrustedContext, offering_id: str) -> ToolResult:
        name = INTENT_TOOLS[intent]
        if name == "get_offering_status":
            return self.get_offering_status(offering_id)
        return getattr(self, name)(ctx, offering_id)
