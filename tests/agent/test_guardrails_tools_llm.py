import pytest

from course_waitlist import DropStatus
from course_waitlist.agent import guardrails as g
from course_waitlist.agent.llm import GroqLLM, LLMConfigurationError
from course_waitlist.agent.schemas import Intent, ToolResult, TrustedContext
from course_waitlist.agent.tools import AssistantTools
from conftest import OFFERING, ok


def test_trusted_context_requires_identity():
    with pytest.raises(ValueError):
        TrustedContext("")
    with pytest.raises(ValueError):
        TrustedContext(None)


def test_message_validation():
    assert g.validate_message("  hi\x00 ") == "hi"
    for bad in ("", "x" * 501, 5):
        with pytest.raises(g.GuardrailError):
            g.validate_message(bad)


def test_intent_validation_defaults_offering_and_checks_format():
    c = TrustedContext("a")
    assert g.validate_intent({"intent": "CHECK_OFFERING_STATUS"}, c, "CS101").offering_id == "CS101"
    with pytest.raises(g.GuardrailError):
        g.validate_intent({"intent": "CHECK_OFFERING_STATUS", "offering_id": "../etc"}, c, "CS101")
    with pytest.raises(g.GuardrailError):
        g.validate_intent({"intent": "REQUEST_DROP", "learner_id": "other"}, c, "CS101")
    assert g.validate_intent({"intent": "REQUEST_DROP", "learner_id": "a"}, c, "CS101").intent == Intent.REQUEST_DROP


def test_claim_guardrail_blocks_success_without_success_result():
    failed = ToolResult("request_enrollment", "PREREQUISITE_NOT_MET", False)
    with pytest.raises(g.GuardrailError):
        g.validate_claims("You are now enrolled!", failed)
    g.validate_claims("You can't join: prerequisites missing.", failed)
    waitlisted = ToolResult("request_enrollment", "WAITLISTED", True)
    with pytest.raises(g.GuardrailError):
        g.validate_claims("You are enrolled.", waitlisted)


def test_result_guardrail_rejects_wrong_tool_or_shape():
    with pytest.raises(g.GuardrailError):
        g.validate_result(ToolResult("request_drop", "OK", True), "request_enrollment")
    with pytest.raises(g.GuardrailError):
        g.validate_result({"status": "OK"}, "request_drop")


def test_tools_use_trusted_identity_and_redact_promoted_learner(make_env):
    repo, svc = make_env(1, ok("a", "w"))
    t = AssistantTools(svc)
    assert t.request_enrollment(TrustedContext("a"), OFFERING).status == "ENROLLED"
    t.request_enrollment(TrustedContext("w"), OFFERING)
    r = t.request_drop(TrustedContext("a"), OFFERING)
    assert r.status == DropStatus.DROPPED_AND_PROMOTED.value
    assert r.data["someone_promoted"] is True and "w" not in str(r.data).replace("waitlisted", "")
    assert repo.enrolled() == ["w"]


def test_tool_for_unknown_learner_is_not_success(make_env):
    _, svc = make_env(1, {})
    r = AssistantTools(svc).request_enrollment(TrustedContext("ghost"), OFFERING)
    assert (r.status, r.success) == ("UNKNOWN_LEARNER", False)


def test_llm_adapter_requires_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(LLMConfigurationError) as e:
        GroqLLM()
    assert "GROQ_API_KEY" in str(e.value)


class _FakeClient:
    """Mimics groq.Groq().chat.completions.create(...)."""

    def __init__(self, content):
        self.chat = self.completions = self
        self._content, self.kwargs = content, None

    def create(self, **kwargs):
        self.kwargs = kwargs
        msg = type("M", (), {"content": self._content})()
        return type("R", (), {"choices": [type("C", (), {"message": msg})()]})()


def test_llm_adapter_parses_json_and_sends_only_the_message():
    client = _FakeClient('{"intent": "REQUEST_DROP", "offering_id": null}')
    out = GroqLLM(client=client, model="m").interpret("drop me")
    assert out["intent"] == "REQUEST_DROP"
    msgs = client.kwargs["messages"]
    assert msgs[1] == {"role": "user", "content": "drop me"}   # no learner identity sent
    assert client.kwargs["model"] == "m" and client.kwargs["temperature"] == 0


def test_llm_adapter_non_json_is_unsupported():
    assert GroqLLM(client=_FakeClient("sure thing!"), model="m").interpret("x") == {"intent": "UNSUPPORTED"}
    assert GroqLLM(client=_FakeClient(None), model="m").interpret("x") == {"intent": "UNSUPPORTED"}


def test_llm_adapter_model_precedence_and_base_url_normalization(monkeypatch):
    import groq

    seen = {}
    monkeypatch.setattr(groq, "Groq", lambda **kw: seen.update(kw) or object())
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1/")
    monkeypatch.setenv("GROQ_MODEL", "from-groq-model")
    monkeypatch.delenv("COURSE_ASSISTANT_MODEL", raising=False)
    llm = GroqLLM()
    assert seen == {"base_url": "https://api.groq.com"}   # no doubled /openai/v1
    assert llm._model == "from-groq-model"
    monkeypatch.setenv("COURSE_ASSISTANT_MODEL", "explicit")
    assert GroqLLM()._model == "explicit"
