import pytest

from course_waitlist.agent.graph import Assistant
from course_waitlist.agent.schemas import TrustedContext


class FakeLLM:
    """Deterministic stand-in: returns a canned structured intent."""

    def __init__(self, output=None, error=None):
        self.output, self.error, self.calls = output, error, []

    def interpret(self, message):
        self.calls.append(message)
        if self.error:
            raise self.error
        return self.output


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def make_assistant(make_env, clock):
    def _make(output, capacity=1, learners=None, error=None):
        repo, svc = make_env(capacity, learners or {})
        llm = FakeLLM(output, error)
        return Assistant(llm, svc, "CS101", clock), repo, svc, llm

    return _make


def ctx(learner_id="a"):
    return TrustedContext(learner_id)
