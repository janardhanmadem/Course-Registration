from __future__ import annotations

import re

from .schemas import Intent, ParsedIntent, ToolResult, TrustedContext

MAX_MESSAGE_LEN = 500
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_OFFERING_ID = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
_ALLOWED_KEYS = {"intent", "offering_id", "learner_id"}  # learner_id is only ever compared, never used


class GuardrailError(Exception):
    """Raised for any rejected input/intent/result. `message` is safe to show."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def validate_message(message: object) -> str:
    if not isinstance(message, str):
        raise GuardrailError("Message must be text.")
    text = _CONTROL.sub("", message).strip()
    if not text:
        raise GuardrailError("Message is empty.")
    if len(text) > MAX_MESSAGE_LEN:
        raise GuardrailError(f"Message is too long (max {MAX_MESSAGE_LEN} characters).")
    return text


def validate_intent(raw: object, ctx: TrustedContext, default_offering_id: str) -> ParsedIntent:
    """Validate the LLM's structured output. The LLM can never choose the learner."""
    if not isinstance(raw, dict):
        raise GuardrailError("I couldn't understand that request.")
    if set(raw) - _ALLOWED_KEYS - {"response_text"}:  # extra prose is ignored, other keys rejected
        raise GuardrailError("I couldn't understand that request.")
    claimed = raw.get("learner_id")
    if claimed is not None and claimed != ctx.learner_id:
        raise GuardrailError("I can only act for the signed-in learner, not for someone else.")
    name = raw.get("intent")
    try:
        intent = Intent(name)
    except ValueError:
        raise GuardrailError(
            "I can only check course status, check your eligibility, enroll you, drop you, "
            "or show your waitlist status."
        ) from None
    offering_id = raw.get("offering_id") or default_offering_id
    if not isinstance(offering_id, str) or not _OFFERING_ID.match(offering_id):
        raise GuardrailError("That course identifier is not valid.")
    return ParsedIntent(intent, offering_id)


_SUCCESS_CLAIMS = re.compile(
    r"\b(you(?:'re| are| have been)?\s+(?:now\s+)?(?:enrolled|dropped|promoted|registered)"
    r"|successfully|enrolled you|dropped you|added you|promoted)\b", re.I)


def validate_result(result: ToolResult, expected_tool: str) -> ToolResult:
    if not isinstance(result, ToolResult) or result.tool != expected_tool:
        raise GuardrailError("Unexpected result from the registration service.")
    if not isinstance(result.status, str) or not isinstance(result.success, bool):
        raise GuardrailError("Unexpected result from the registration service.")
    return result


def validate_claims(text: str, result: ToolResult) -> str:
    """Reject reply text that claims success when Part A did not report success."""
    if not result.success and _SUCCESS_CLAIMS.search(text):
        raise GuardrailError("Reply claimed success without a successful service result.")
    if result.status == "WAITLISTED" and re.search(r"\benrolled\b", text, re.I):
        raise GuardrailError("Reply claimed enrollment for a waitlist outcome.")
    return text
