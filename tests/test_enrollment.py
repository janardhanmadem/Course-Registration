from course_waitlist import EnrollmentStatus as E
from conftest import OFFERING, ok


def test_enroll_when_capacity_available(make_env):
    repo, svc = make_env(2, ok("a"))
    assert svc.enroll(OFFERING, "a").status == E.ENROLLED
    assert repo.enrolled() == ["a"] and repo.waitlist() == []
    repo.check_invariants()


def test_waitlisted_when_full(make_env):
    repo, svc = make_env(1, ok("a", "b"))
    svc.enroll(OFFERING, "a")
    r = svc.enroll(OFFERING, "b")
    assert r.status == E.WAITLISTED and r.waitlist_position == 1
    assert repo.enrolled() == ["a"] and repo.waitlist() == ["b"]
    repo.check_invariants()


def test_duplicate_enrollment_and_waitlist(make_env):
    repo, svc = make_env(1, ok("a", "b"))
    svc.enroll(OFFERING, "a")
    svc.enroll(OFFERING, "b")
    assert svc.enroll(OFFERING, "a").status == E.ALREADY_ENROLLED
    assert svc.enroll(OFFERING, "b").status == E.ALREADY_WAITLISTED
    assert repo.enrolled() == ["a"] and repo.waitlist() == ["b"]
    repo.check_invariants()


def test_prerequisite_failure_neither_enrolled_nor_waitlisted(make_env):
    repo, svc = make_env(1, {"x": set(), "a": {"MATH1"}})
    assert svc.enroll(OFFERING, "x").status == E.PREREQUISITE_NOT_MET  # seat free
    svc.enroll(OFFERING, "a")
    assert svc.enroll(OFFERING, "x").status == E.PREREQUISITE_NOT_MET  # full
    assert repo.enrolled() == ["a"] and repo.waitlist() == []
    repo.check_invariants()


def test_prerequisite_message_names_missing_prerequisites(make_env):
    repo, svc = make_env(1, {"x": set()})
    r = svc.enroll(OFFERING, "x")
    assert r.status == E.PREREQUISITE_NOT_MET
    assert "MATH1" in r.message
