# Part A Design (as implemented)

## Scope and boundary
One offering, in-memory. `RegistrationService` (src/course_waitlist/service.py) holds all business rules; `InMemoryRepository` holds state only; `cli.py` is a scripted demo plus an interactive mode. Enrollment and drop rules live in the service, but the CLI's `add_learner` and `update_learner` commands write learner records through the repository directly (without the service lock), which is acceptable for a single-user demo. The optional Part B assistant is described separately in [PART_B_DESIGN.md](PART_B_DESIGN.md).

## Model
- `Offering(offering_id, capacity, prerequisite_ids)`; `Learner(learner_id, completed_prerequisite_ids)`.
- Repository keeps `enrolled` (list) and `waitlist` (list, index 0 = earliest). Reads return copies.
- Results are enums (`EnrollmentStatus`, `DropStatus`) in frozen dataclasses; behavior never depends on message text.

## Enrollment
Order of checks: valid input → known offering → known learner → already enrolled → already waitlisted → prerequisites → seat available (enroll) else append to waitlist. Duplicate checks precede prerequisites, so an enrolled learner gets `ALREADY_ENROLLED` even if their data changed. Only the final step mutates.

## Prerequisites
Eligible iff offering prerequisites ⊆ learner's completed set. Checked on enrollment and again at promotion.

## Drop and promotion
Validate and confirm the learner is enrolled (else `NOT_ENROLLED`, no mutation). Remove the enrollment, then scan the waitlist earliest-first and promote the first eligible learner, removing only that entry. **Ineligible entries are skipped but retained in their original relative order.** If nobody is eligible the seat stays open (`DROPPED_NO_ELIGIBLE_WAITLIST_CANDIDATE`). A waitlist entry whose learner no longer exists is treated as ineligible (skipped, retained).

## Read-only queries
Three additive methods on `RegistrationService`, each taking the same lock and mutating nothing. They were added for the optional Part B assistant, so it can answer questions without reading repository internals or duplicating the prerequisite rule:
- `offering_summary(offering_id)` returns `OfferingSummary`: capacity, enrolled count, seats available, waitlist count and prerequisite IDs. It holds counts only, never learner IDs (unlike `snapshot()`, which lists everyone and is meant for the demo CLI and tests).
- `check_eligibility(offering_id, learner_id)` returns `EligibilityResult`: whether the learner meets the prerequisites, and which ones are missing. It uses the same rule as enrollment and promotion.
- `learner_status(offering_id, learner_id)` returns `LearnerStatus`: `ENROLLED`, `WAITLISTED` (with the 1-based position) or `NOT_REGISTERED`.

All three return a `QueryStatus` (`OK`, `UNKNOWN_LEARNER`, `UNKNOWN_OFFERING`, `INVALID_REQUEST`). Behavior of `enroll` and `drop` is unchanged. Tests: `tests/test_queries.py`.

## Atomicity
Every state-changing method runs under one `threading.RLock`, validating before mutating. The drop and promotion happen in one critical section. This is process-local only; it does not coordinate multiple processes. The repository's write methods are public and unlocked, so a caller that uses the repository directly bypasses the lock; all registration changes must go through `RegistrationService`.

## Invariants
Enrolled ≤ capacity; no duplicates in either list; lists disjoint; enrolled learners meet prerequisites; remaining waitlist order preserved. `check_invariants()` asserts them and is called throughout the tests.

## Assumptions / tradeoffs
- No starter project was supplied, so this is a from-scratch prototype.
- Waitlist capacity is unbounded. Waitlisted learners are not re-validated until promotion.
- `waitlist_position` is returned for `WAITLISTED` only.
- A learner removed from the repository while still enrolled cannot be dropped (`UNKNOWN_LEARNER`) and keeps the seat. Only the test/demo helper `remove_learner` can cause this; learner removal is not a supported operation.
- A waitlisted learner cannot leave the waitlist: `drop` returns `NOT_ENROLLED`. The spec defines no waitlist-leave operation, so none was added.
- Out of scope: persistence, API, UI, multiple offerings, authentication.
