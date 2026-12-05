from course_waitlist import DropStatus as D
from conftest import OFFERING, ok


def full_env(make_env, extra=None):
    learners = {**ok("a", "w1", "w2", "w3"), **(extra or {})}
    repo, svc = make_env(1, learners)
    svc.enroll(OFFERING, "a")
    for w in ("w1", "w2", "w3"):
        svc.enroll(OFFERING, w)
    return repo, svc


def test_drop_promotes_earliest_and_preserves_fifo(make_env):
    repo, svc = full_env(make_env)
    r = svc.drop(OFFERING, "a")
    assert r.status == D.DROPPED_AND_PROMOTED and r.promoted_learner_id == "w1"
    assert repo.enrolled() == ["w1"] and repo.waitlist() == ["w2", "w3"]
    repo.check_invariants()


def test_ineligible_skipped_but_retained(make_env):
    repo, svc = full_env(make_env)
    repo.get_learner("w1").completed_prerequisite_ids.clear()  # lost eligibility while waiting
    r = svc.drop(OFFERING, "a")
    assert r.promoted_learner_id == "w2"  # prerequisites rechecked at promotion
    assert repo.waitlist() == ["w1", "w3"]  # w1 retained in original relative order
    repo.check_invariants()


def test_all_ineligible_leaves_seat_open_and_queue_intact(make_env):
    repo, svc = full_env(make_env)
    for w in ("w1", "w2", "w3"):
        repo.get_learner(w).completed_prerequisite_ids.clear()
    r = svc.drop(OFFERING, "a")
    assert r.status == D.DROPPED_NO_ELIGIBLE_WAITLIST_CANDIDATE
    assert repo.enrolled() == [] and repo.waitlist() == ["w1", "w2", "w3"]
    assert repo.seats_available() == 1
    repo.check_invariants()


def test_stale_waitlist_entry_skipped_and_retained(make_env):
    repo, svc = full_env(make_env)
    repo.remove_learner("w1")
    assert svc.drop(OFFERING, "a").promoted_learner_id == "w2"
    assert repo.waitlist() == ["w1", "w3"]


def test_repeated_drop_does_not_mutate(make_env):
    repo, svc = full_env(make_env)
    svc.drop(OFFERING, "a")
    before = svc.snapshot()
    assert svc.drop(OFFERING, "a").status == D.NOT_ENROLLED
    assert svc.snapshot() == before
    repo.check_invariants()
