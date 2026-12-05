import pytest

from course_waitlist import DropStatus as D, EnrollmentStatus as E
from conftest import OFFERING, ok


@pytest.mark.parametrize("off,lid,status", [
    ("NOPE", "a", E.UNKNOWN_OFFERING),
    (OFFERING, "ghost", E.UNKNOWN_LEARNER),
    ("", "a", E.INVALID_REQUEST),
    (OFFERING, "  ", E.INVALID_REQUEST),
    (OFFERING, None, E.INVALID_REQUEST),
    (None, "a", E.INVALID_REQUEST),
])
def test_invalid_enroll_no_mutation(make_env, off, lid, status):
    repo, svc = make_env(1, ok("a"))
    before = svc.snapshot()
    assert svc.enroll(off, lid).status == status
    assert svc.snapshot() == before


@pytest.mark.parametrize("off,lid,status", [
    ("NOPE", "a", D.UNKNOWN_OFFERING),
    (OFFERING, "ghost", D.UNKNOWN_LEARNER),
    (OFFERING, "", D.INVALID_REQUEST),
    (OFFERING, 5, D.INVALID_REQUEST),
    (OFFERING, "a", D.NOT_ENROLLED),
])
def test_invalid_drop_no_mutation(make_env, off, lid, status):
    repo, svc = make_env(1, ok("a", "b"))
    svc.enroll(OFFERING, "b")
    before = svc.snapshot()
    assert svc.drop(off, lid).status == status
    assert svc.snapshot() == before
    repo.check_invariants()


def test_waitlisted_learner_drop_is_not_enrolled_and_keeps_entry(make_env):
    repo, svc = make_env(1, ok("a", "b"))
    svc.enroll(OFFERING, "a")
    svc.enroll(OFFERING, "b")
    before = svc.snapshot()
    assert svc.drop(OFFERING, "b").status == D.NOT_ENROLLED
    assert svc.snapshot() == before
    repo.check_invariants()
