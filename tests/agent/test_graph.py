import pytest

from course_waitlist.agent.schemas import ReplyKind as K
from agent.conftest import ctx
from conftest import ok


def intent(name, **extra):
    return {"intent": name, **extra}


def test_read_only_status_needs_no_confirmation(make_assistant):
    a, repo, svc, _ = make_assistant(intent("CHECK_OFFERING_STATUS"), 2, ok("a"))
    r = a.send("how many seats?", ctx())
    assert r.kind == K.INFO and "2 of 2 seats open" in r.text
    assert r.thread_id is None


def test_enrollment_pauses_then_confirmed_reaches_part_a(make_assistant):
    a, repo, svc, _ = make_assistant(intent("REQUEST_ENROLLMENT"), 1, ok("a"))
    r = a.send("enroll me", ctx())
    assert r.kind == K.PENDING_CONFIRMATION
    assert repo.enrolled() == []                      # no mutation before confirmation
    done = a.resume(r.thread_id, r.action_id, True, ctx())
    assert done.kind == K.SUCCESS and repo.enrolled() == ["a"]
    repo.check_invariants()


def test_rejected_enrollment_does_not_mutate(make_assistant):
    a, repo, svc, _ = make_assistant(intent("REQUEST_ENROLLMENT"), 1, ok("a"))
    r = a.send("enroll me", ctx())
    done = a.resume(r.thread_id, r.action_id, False, ctx())
    assert done.kind == K.CANCELLED and repo.enrolled() == [] and repo.waitlist() == []


def test_full_course_confirmed_enrollment_is_waitlist_not_enrolled(make_assistant):
    a, repo, svc, _ = make_assistant(intent("REQUEST_ENROLLMENT"), 1, ok("a", "b"))
    svc.enroll("CS101", "b")
    r = a.send("enroll me", ctx("a"))
    done = a.resume(r.thread_id, r.action_id, True, ctx("a"))
    assert done.kind == K.SUCCESS and "waitlist" in done.text and "now enrolled" not in done.text
    assert repo.waitlist() == ["a"]


def test_drop_pauses_then_confirmed_triggers_fifo_promotion(make_assistant):
    a, repo, svc, _ = make_assistant(intent("REQUEST_DROP"), 1, ok("a", "w1", "w2"))
    for x in ("a", "w1", "w2"):
        svc.enroll("CS101", x)
    r = a.send("drop me", ctx("a"))
    assert r.kind == K.PENDING_CONFIRMATION and repo.enrolled() == ["a"]
    done = a.resume(r.thread_id, r.action_id, True, ctx("a"))
    assert done.kind == K.SUCCESS and repo.enrolled() == ["w1"] and repo.waitlist() == ["w2"]
    assert "w1" not in done.text                       # promoted learner's identity is not revealed


def test_ineligible_outcome_comes_from_part_a(make_assistant):
    a, repo, svc, _ = make_assistant(intent("REQUEST_ENROLLMENT"), 1, {"x": set()})
    r = a.send("enroll me", ctx("x"))
    done = a.resume(r.thread_id, r.action_id, True, ctx("x"))
    assert done.kind == K.REJECTED and "MATH1" in done.text
    assert repo.enrolled() == [] and repo.waitlist() == []


def test_service_revalidates_after_confirmation(make_assistant):
    a, repo, svc, _ = make_assistant(intent("REQUEST_ENROLLMENT"), 1, ok("a", "b"))
    r = a.send("enroll me", ctx("a"))                  # seat free at ask time
    svc.enroll("CS101", "b")                           # someone else takes it while pending
    done = a.resume(r.thread_id, r.action_id, True, ctx("a"))
    assert "waitlist" in done.text and repo.enrolled() == ["b"] and repo.waitlist() == ["a"]


def test_mismatched_action_id_does_not_write(make_assistant):
    a, repo, svc, _ = make_assistant(intent("REQUEST_ENROLLMENT"), 1, ok("a"))
    r = a.send("enroll me", ctx())
    done = a.resume(r.thread_id, "not-the-action-id", True, ctx())
    assert done.kind == K.CANCELLED and repo.enrolled() == []


def test_stale_confirmation_does_not_write(make_assistant, clock):
    a, repo, svc, _ = make_assistant(intent("REQUEST_ENROLLMENT"), 1, ok("a"))
    r = a.send("enroll me", ctx())
    clock.now += 301
    done = a.resume(r.thread_id, r.action_id, True, ctx())
    assert done.kind == K.CANCELLED and "expired" in done.text and repo.enrolled() == []


def test_confirmation_cannot_be_reused_or_resumed_by_another_learner(make_assistant):
    a, repo, svc, _ = make_assistant(intent("REQUEST_ENROLLMENT"), 2, ok("a", "b"))
    r = a.send("enroll me", ctx("a"))
    hijack = a.resume(r.thread_id, r.action_id, True, ctx("b"))
    assert hijack.kind == K.CANCELLED and repo.enrolled() == []
    assert a.resume(r.thread_id, r.action_id, True, ctx("a")).kind == K.SUCCESS
    again = a.resume(r.thread_id, r.action_id, True, ctx("a"))
    assert again.kind == K.CANCELLED and repo.enrolled() == ["a"]


def test_typed_learner_id_cannot_override_trusted_identity(make_assistant):
    a, repo, svc, _ = make_assistant(intent("REQUEST_ENROLLMENT", learner_id="b"), 2, ok("a", "b"))
    r = a.send("enroll b please", ctx("a"))
    assert r.kind == K.VALIDATION_FAILURE and repo.enrolled() == []


def test_llm_text_claiming_success_is_ignored(make_assistant):
    a, repo, svc, _ = make_assistant(
        intent("CHECK_ELIGIBILITY", response_text="Great news, you are enrolled!"), 1, {"x": set()})
    r = a.send("am I eligible?", ctx("x"))
    assert "enrolled" not in r.text and "do not meet" in r.text


@pytest.mark.parametrize("out", [intent("DELETE_ALL"), {"intent": "UNSUPPORTED"}, "text", None,
                                 {"intent": "CHECK_OFFERING_STATUS", "sql": "drop table"}])
def test_unsupported_or_malformed_intent_rejected(make_assistant, out):
    a, repo, svc, _ = make_assistant(out, 1, ok("a"))
    r = a.send("hack", ctx())
    assert r.kind == K.VALIDATION_FAILURE and repo.enrolled() == []


def test_bad_input_never_reaches_llm(make_assistant):
    a, repo, svc, llm = make_assistant(intent("CHECK_OFFERING_STATUS"))
    assert a.send("x" * 501, ctx()).kind == K.VALIDATION_FAILURE
    assert a.send("   ", ctx()).kind == K.VALIDATION_FAILURE
    assert a.send(123, ctx()).kind == K.VALIDATION_FAILURE
    assert llm.calls == []


def test_llm_failure_is_reported_safely(make_assistant):
    a, repo, svc, _ = make_assistant(None, 1, ok("a"), error=RuntimeError("secret-key-123"))
    r = a.send("enroll me", ctx())
    assert r.kind == K.SERVICE_FAILURE and "secret" not in r.text and repo.enrolled() == []


def test_waitlist_status_is_learner_scoped(make_assistant):
    a, repo, svc, _ = make_assistant(intent("CHECK_WAITLIST_STATUS"), 1, ok("a", "b"))
    svc.enroll("CS101", "a"); svc.enroll("CS101", "b")
    assert "position 1" in a.send("where am I?", ctx("b")).text
    assert "enrolled in" in a.send("where am I?", ctx("a")).text
