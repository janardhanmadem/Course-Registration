from course_waitlist import QueryStatus as Q, RegistrationState as S
from conftest import OFFERING, ok


def test_offering_summary_has_counts_only(make_env):
    repo, svc = make_env(1, ok("a", "b"))
    svc.enroll(OFFERING, "a")
    svc.enroll(OFFERING, "b")
    s = svc.offering_summary(OFFERING)
    assert (s.status, s.capacity, s.enrolled_count, s.seats_available, s.waitlist_count) == (Q.OK, 1, 1, 0, 1)
    assert s.prerequisite_ids == ("MATH1",)
    flat = [x for v in vars(s).values() for x in (v if isinstance(v, tuple) else (v,))]
    assert "a" not in flat and "b" not in flat  # no learner IDs anywhere in the summary


def test_offering_summary_unknown_offering(make_env):
    _, svc = make_env(1, {})
    assert svc.offering_summary("NOPE").status == Q.UNKNOWN_OFFERING
    assert svc.offering_summary("").status == Q.INVALID_REQUEST


def test_check_eligibility_names_missing(make_env):
    _, svc = make_env(1, {"x": set(), "a": {"MATH1"}})
    r = svc.check_eligibility(OFFERING, "x")
    assert (r.status, r.eligible, r.missing_prerequisite_ids) == (Q.OK, False, ("MATH1",))
    assert svc.check_eligibility(OFFERING, "a").eligible is True
    assert svc.check_eligibility(OFFERING, "ghost").status == Q.UNKNOWN_LEARNER
    assert svc.check_eligibility("NOPE", "a").status == Q.UNKNOWN_OFFERING


def test_learner_status_and_position(make_env):
    repo, svc = make_env(1, ok("a", "b", "c", "n"))
    for x in ("a", "b", "c"):
        svc.enroll(OFFERING, x)
    assert svc.learner_status(OFFERING, "a").state == S.ENROLLED
    r = svc.learner_status(OFFERING, "c")
    assert (r.state, r.waitlist_position) == (S.WAITLISTED, 2)
    assert svc.learner_status(OFFERING, "n").state == S.NOT_REGISTERED
    assert svc.learner_status(OFFERING, "ghost").status == Q.UNKNOWN_LEARNER


def test_queries_do_not_mutate(make_env):
    repo, svc = make_env(1, ok("a", "b"))
    svc.enroll(OFFERING, "a")
    svc.enroll(OFFERING, "b")
    before = svc.snapshot()
    svc.offering_summary(OFFERING); svc.check_eligibility(OFFERING, "b"); svc.learner_status(OFFERING, "b")
    assert svc.snapshot() == before
