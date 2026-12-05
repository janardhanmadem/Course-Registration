import random
import threading
import time

from course_waitlist import EnrollmentStatus as E, InMemoryRepository, Offering
from conftest import OFFERING, ok


class SlowRepository(InMemoryRepository):
    """Sleeps inside writes so that, without the service lock, concurrent
    check-then-act sequences reliably interleave."""

    def add_enrollment(self, learner_id):
        time.sleep(0.01)
        super().add_enrollment(learner_id)

    def add_waitlist_entry(self, learner_id):
        time.sleep(0.01)
        super().add_waitlist_entry(learner_id)

    def remove_enrollment(self, learner_id):
        time.sleep(0.01)
        super().remove_enrollment(learner_id)


def make_slow(capacity, learners):
    from course_waitlist import Learner, RegistrationService

    repo = SlowRepository(Offering(OFFERING, capacity, frozenset({"MATH1"})))
    for lid, done in learners.items():
        repo.add_learner(Learner(lid, set(done)))
    return repo, RegistrationService(repo)


def test_random_operations_keep_invariants(make_env):
    rng = random.Random(1234)
    ids = [f"l{i}" for i in range(12)]
    learners = ok(*ids[:9]) | {i: set() for i in ids[9:]}
    repo, svc = make_env(3, learners)
    for _ in range(500):
        lid = rng.choice(ids)
        if rng.random() < 0.6:
            svc.enroll(OFFERING, lid)
        else:
            svc.drop(OFFERING, lid)
        repo.check_invariants()


def test_concurrent_last_seat():
    for _ in range(5):
        repo, svc = make_slow(1, ok("a", "b"))
        barrier = threading.Barrier(2)
        results = {}

        def go(lid):
            barrier.wait()
            results[lid] = svc.enroll(OFFERING, lid).status

        ts = [threading.Thread(target=go, args=(x,)) for x in ("a", "b")]
        [t.start() for t in ts]
        [t.join() for t in ts]
        assert sorted(results.values(), key=str) == [E.ENROLLED, E.WAITLISTED]
        assert len(repo.enrolled()) == 1 and len(repo.waitlist()) == 1
        repo.check_invariants()


def test_concurrent_drops_promote_once():
    repo, svc = make_slow(1, ok("a", "w1", "w2"))
    for x in ("a", "w1", "w2"):
        svc.enroll(OFFERING, x)
    results = []
    ts = [threading.Thread(target=lambda: results.append(svc.drop(OFFERING, "a").status))
          for _ in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(r.value for r in results) == ["DROPPED_AND_PROMOTED"] + ["NOT_ENROLLED"] * 3
    assert repo.enrolled() == ["w1"] and repo.waitlist() == ["w2"]
    repo.check_invariants()
