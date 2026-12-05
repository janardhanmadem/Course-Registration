import pytest

from course_waitlist import InMemoryRepository, Learner, Offering, RegistrationService

OFFERING = "CS101"


@pytest.fixture
def make_env():
    def _make(capacity=2, learners=None):
        repo = InMemoryRepository(Offering(OFFERING, capacity, frozenset({"MATH1"})))
        for lid, done in (learners or {}).items():
            repo.add_learner(Learner(lid, set(done)))
        return repo, RegistrationService(repo)

    return _make


def ok(*ids):
    return {i: {"MATH1"} for i in ids}
