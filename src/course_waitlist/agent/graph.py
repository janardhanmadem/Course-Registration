from __future__ import annotations

import time
import uuid
from typing import Any, Callable, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from course_waitlist import RegistrationService

from .guardrails import (
    GuardrailError,
    validate_claims,
    validate_intent,
    validate_message,
    validate_result,
)
from .llm import LLMClient
from .schemas import (
    WRITE_INTENTS,
    AssistantReply,
    Intent,
    ReplyKind,
    ToolResult,
    TrustedContext,
)
from .tools import INTENT_TOOLS, AssistantTools

CONFIRMATION_TTL_SECONDS = 300


class State(TypedDict, total=False):
    message: str
    learner_id: str          # copied from TrustedContext only
    intent: str
    offering_id: str
    action_id: str
    expires_at: float
    outcome: str             # "ok" | "cancelled" | "invalid"
    tool_result: dict
    reply_kind: str
    reply_text: str


def _describe(intent: Intent, offering_id: str) -> str:
    verb = "enroll you in" if intent == Intent.REQUEST_ENROLLMENT else "drop you from"
    return f"Do you want me to {verb} {offering_id}?"


def render(result: ToolResult, intent: Intent, offering_id: str) -> tuple[ReplyKind, str]:
    """Fixed templates built only from the authoritative Part A result. The LLM
    never writes the reply, so it cannot invent a success."""
    d, st = result.data, result.status
    if intent == Intent.CHECK_OFFERING_STATUS:
        if not result.success:
            return ReplyKind.REJECTED, f"I couldn't find the course {offering_id}."
        pre = ", ".join(d["prerequisite_ids"]) or "none"
        return ReplyKind.INFO, (f"{offering_id}: {d['seats_available']} of {d['capacity']} seats open, "
                                f"{d['waitlist_count']} on the waitlist. Prerequisites: {pre}.")
    if intent == Intent.CHECK_ELIGIBILITY:
        if not result.success:
            return ReplyKind.REJECTED, f"I couldn't check eligibility ({st})."
        if d["eligible"]:
            return ReplyKind.INFO, f"You meet the prerequisites for {offering_id}."
        return ReplyKind.INFO, ("You do not meet the prerequisites for "
                                f"{offering_id}. Missing: {', '.join(d['missing_prerequisite_ids'])}.")
    if intent == Intent.CHECK_WAITLIST_STATUS:
        if not result.success:
            return ReplyKind.REJECTED, f"I couldn't look up your status ({st})."
        if d["state"] == "ENROLLED":
            return ReplyKind.INFO, f"You are enrolled in {offering_id}."
        if d["state"] == "WAITLISTED":
            return ReplyKind.INFO, f"You are on the waitlist for {offering_id}, position {d['waitlist_position']}."
        return ReplyKind.INFO, f"You are not enrolled or waitlisted for {offering_id}."
    if intent == Intent.REQUEST_ENROLLMENT:
        if st == "ENROLLED":
            return ReplyKind.SUCCESS, f"Done: you are now enrolled in {offering_id}."
        if st == "WAITLISTED":
            return ReplyKind.SUCCESS, (f"{offering_id} is full, so you were added to the waitlist at "
                                       f"position {d['waitlist_position']}. You do not have a seat yet.")
        table = {
            "ALREADY_ENROLLED": "You are already registered for this course.",
            "ALREADY_WAITLISTED": "You are already on the waitlist for this course.",
            "PREREQUISITE_NOT_MET": "You can't join because you haven't met the prerequisites. " + d["service_message"],
        }
        return ReplyKind.REJECTED, table.get(st, f"The request was not completed ({st}).")
    if st == "DROPPED_AND_PROMOTED":
        return ReplyKind.SUCCESS, f"Done: you were dropped from {offering_id}, and the next eligible waitlisted learner took your seat."
    if st == "DROPPED_NO_ELIGIBLE_WAITLIST_CANDIDATE":
        return ReplyKind.SUCCESS, f"Done: you were dropped from {offering_id}. The seat is now open."
    if st == "NOT_ENROLLED":
        return ReplyKind.REJECTED, "You are not enrolled in this course, so there is nothing to drop."
    return ReplyKind.REJECTED, f"The request was not completed ({st})."


def build_graph(llm: LLMClient, service: RegistrationService, default_offering_id: str,
                clock: Callable[[], float] = time.time):
    tools = AssistantTools(service)

    def ctx_of(state: State) -> TrustedContext:
        return TrustedContext(state["learner_id"])

    def fail(kind: ReplyKind, text: str) -> State:
        return {"outcome": "invalid", "reply_kind": kind.value, "reply_text": text}

    def validate_input(state: State) -> State:
        try:
            return {"message": validate_message(state.get("message"))}
        except GuardrailError as e:
            return fail(ReplyKind.VALIDATION_FAILURE, e.message)

    def interpret(state: State) -> State:
        try:
            raw = llm.interpret(state["message"])
        except Exception:  # provider/network failure; details are not shown to the learner
            return fail(ReplyKind.SERVICE_FAILURE, "The assistant is unavailable right now. Please try again later.")
        try:
            parsed = validate_intent(raw, ctx_of(state), default_offering_id)
        except GuardrailError as e:
            return fail(ReplyKind.VALIDATION_FAILURE, e.message)
        return {"intent": parsed.intent.value, "offering_id": parsed.offering_id}

    def prepare_confirmation(state: State) -> State:
        # Runs once (before the interrupt) so the action id/expiry survive the resume.
        return {"action_id": uuid.uuid4().hex, "expires_at": clock() + CONFIRMATION_TTL_SECONDS}

    def confirm(state: State) -> State:
        intent, offering = Intent(state["intent"]), state["offering_id"]
        answer = interrupt({"action_id": state["action_id"], "prompt": _describe(intent, offering)})
        if not isinstance(answer, dict) or answer.get("action_id") != state["action_id"]:
            return {"outcome": "cancelled", "reply_kind": ReplyKind.CANCELLED.value,
                    "reply_text": "That confirmation did not match the pending request, so nothing was changed."}
        if clock() > state["expires_at"]:
            return {"outcome": "cancelled", "reply_kind": ReplyKind.CANCELLED.value,
                    "reply_text": "That request expired, so nothing was changed. Please ask again."}
        if answer.get("decision") != "confirm":
            return {"outcome": "cancelled", "reply_kind": ReplyKind.CANCELLED.value,
                    "reply_text": "Okay, cancelled. Nothing was changed."}
        return {"outcome": "ok"}

    def run_tool(state: State) -> State:
        intent, offering = Intent(state["intent"]), state["offering_id"]
        try:
            result = validate_result(tools.run(intent, ctx_of(state), offering), INTENT_TOOLS[intent])
            kind, text = render(result, intent, offering)
            validate_claims(text, result)
        except GuardrailError as e:
            return fail(ReplyKind.SERVICE_FAILURE, e.message)
        return {"tool_result": {"status": result.status}, "reply_kind": kind.value, "reply_text": text}

    def route_after_validation(state: State) -> str:
        return END if state.get("outcome") == "invalid" else "interpret"

    def route_after_interpret(state: State) -> str:
        if state.get("outcome") == "invalid":
            return END
        return "prepare_confirmation" if Intent(state["intent"]) in WRITE_INTENTS else "run_tool"

    def route_after_confirm(state: State) -> str:
        return "run_tool" if state.get("outcome") == "ok" else END

    g = StateGraph(State)
    g.add_node("validate_input", validate_input)
    g.add_node("interpret", interpret)
    g.add_node("prepare_confirmation", prepare_confirmation)
    g.add_node("confirm", confirm)
    g.add_node("run_tool", run_tool)
    g.add_edge(START, "validate_input")
    g.add_conditional_edges("validate_input", route_after_validation, ["interpret", END])
    g.add_conditional_edges("interpret", route_after_interpret, ["prepare_confirmation", "run_tool", END])
    g.add_edge("prepare_confirmation", "confirm")
    g.add_conditional_edges("confirm", route_after_confirm, ["run_tool", END])
    g.add_edge("run_tool", END)
    return g.compile(checkpointer=MemorySaver())


class Assistant:
    """Public entry point. Binds each pending thread to the learner who started
    it, so a different learner cannot resume it."""

    def __init__(self, llm: LLMClient, service: RegistrationService, offering_id: str,
                 clock: Callable[[], float] = time.time) -> None:
        self._graph = build_graph(llm, service, offering_id, clock)
        self._owners: dict[str, str] = {}

    def send(self, message: str, ctx: TrustedContext) -> AssistantReply:
        thread_id = uuid.uuid4().hex  # server-generated; never taken from the user
        self._owners[thread_id] = ctx.learner_id
        return self._reply(self._graph.invoke(
            {"message": message, "learner_id": ctx.learner_id}, self._cfg(thread_id)), thread_id)

    def resume(self, thread_id: str, action_id: str, confirmed: bool, ctx: TrustedContext) -> AssistantReply:
        if self._owners.get(thread_id) != ctx.learner_id or not self._is_pending(thread_id):
            return AssistantReply(ReplyKind.CANCELLED, "There is no pending request to confirm.")
        decision = {"action_id": action_id, "decision": "confirm" if confirmed else "reject"}
        out = self._graph.invoke(Command(resume=decision), self._cfg(thread_id))
        return self._reply(out, thread_id)

    # -- internals --
    @staticmethod
    def _cfg(thread_id: str) -> dict[str, Any]:
        return {"configurable": {"thread_id": thread_id}}

    def _is_pending(self, thread_id: str) -> bool:
        return bool(self._graph.get_state(self._cfg(thread_id)).next)

    def _reply(self, out: dict, thread_id: str) -> AssistantReply:
        if "__interrupt__" in out:
            payload = out["__interrupt__"][0].value
            return AssistantReply(ReplyKind.PENDING_CONFIRMATION, payload["prompt"] + " (confirm / cancel)",
                                  thread_id, payload["action_id"])
        return AssistantReply(ReplyKind(out["reply_kind"]), out["reply_text"])
