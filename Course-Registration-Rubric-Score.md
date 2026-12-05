# Course Registration: Self-Assessment Scorecard

> **Read this first.** The assessment PDF tells the candidate to use "the AI-Assisted scorecard in `Course-Registration-Rubric-Score.md`", but the official rubric file was **not supplied** and its categories and scoring scale are unknown. This file is therefore **not the official rubric**. It is a candidate self-assessment built only from what the PDF states: the seven acceptance criteria, the deliverables list, the scope boundaries and the candidate expectations. Ratings are **Met / Partial / Not met** with evidence, not numeric scores. If the official rubric is provided, map this evidence onto it.
>
> Assessed: 2026-12-05. Prepared with AI assistance, so this is an AI-drafted self-assessment, not an independent human review.

**Scope used:** no starter project was supplied, so the PDF's fallback applies: a small Python service plus CLI with an in-memory store, for one offering. Optional Part B (AI assistant) is extra, outside the PDF's required scope.

## 1. Acceptance criteria

| # | Criterion (from the PDF) | Rating | Evidence |
|---|---|---|---|
| 1 | Enrollment succeeds when capacity remains and prerequisites are met | Met | `tests/test_enrollment.py::test_enroll_when_capacity_available` |
| 2 | When full, an eligible learner joins the waitlist once; duplicates create no duplicate records | Met | `test_waitlisted_when_full`, `test_duplicate_enrollment_and_waitlist` |
| 3 | Drop opens a seat and promotes the earliest eligible waitlisted learner | Met | `tests/test_drop_and_promotion.py::test_drop_promotes_earliest_and_preserves_fifo` |
| 4 | An ineligible learner is not enrolled or promoted; skip/retain policy applied consistently | Met | `test_ineligible_skipped_but_retained`, `test_all_ineligible_leaves_seat_open_and_queue_intact`, `test_stale_waitlist_entry_skipped_and_retained`, `test_prerequisite_failure_neither_enrolled_nor_waitlisted`; policy in `PART_A_DESIGN.md` |
| 5 | Invalid requests and duplicate drops return clear results and do not corrupt state | Met | `tests/test_validation.py` (unknown offering/learner, empty/None/non-string IDs, not-enrolled, waitlisted-learner drop), `test_repeated_drop_does_not_mutate`; each asserts state unchanged |
| 6 | Tests cover capacity, full, duplicates, FIFO, prerequisite failure, invalid/repeated drops; concurrency test where practical | Met | Tests above plus `tests/test_invariants.py::test_concurrent_last_seat`, `test_concurrent_drops_promote_once`, `test_random_operations_keep_invariants`. The concurrency tests were mutation-checked: with the lock removed they fail. "Preserve the starter's locking pattern" does not apply (no starter) |
| 7 | AI used for at least one engineering activity, with prompts, summaries, accept/edit/reject decisions and verification recorded | Met | `AI-USAGE.md` has 7 logged activities, each with the prompt or trigger, an AI summary, accept/edit/reject decisions, files affected and verification evidence. It also holds a 42-entry prompt log (quoted exactly; entries that only pasted output or asked to re-run tests are summarized in brackets), a candid contribution statement and a table of the owner's manual-test findings. Activity 2 alone covers every element: prompt, findings, accepted decisions, and a mutation check showing the strengthened tests fail without the lock. Caveats: AI responses are summarized, not verbatim (the criterion allows a summary); the interactive CLI has no automated tests, only manual verification, which Activity 7 states |

## 2. Deliverables

| Deliverable (from the PDF) | Status | Where |
|---|---|---|
| Runnable code and focused automated tests | Done | `src/course_waitlist/`, `tests/` |
| Design specification (service boundary, data design, invariants, promotion rule, concurrency approach, assumptions, tradeoffs) | Done | `PART_A_DESIGN.md` (kept in step with the code, including the added read-only query methods) |
| AI prompt and use record | Done, with limits above | `AI-USAGE.md` |
| Brief setup and run instructions, including test commands | Done | `README.md` |
| Concise limitations and follow-up risks | Done | `README.md` "Known limitations", `PART_A_DESIGN.md` "Assumptions / tradeoffs" |

## 3. Required assumptions (the PDF asks for them explicitly)

- **Prerequisite rule:** a learner is eligible if the offering's prerequisite set is a subset of the learner's completed set. Checked at enrollment and again at promotion.
- **Ineligible learner at the front of the queue:** **skipped for that promotion attempt but retained** in the waitlist in its original relative order; the earliest *eligible* learner is promoted. If nobody is eligible the seat stays open. A waitlist entry whose learner record no longer exists is treated as ineligible (skipped, retained).
- **Duplicates:** checked before prerequisites, so an enrolled learner gets `ALREADY_ENROLLED` even if their data later changed.

## 4. Candidate expectations

| Expectation | Rating | Notes |
|---|---|---|
| Understand the supplied project first | N/A | No starter was supplied; the folder held only the plan and this PDF |
| State prerequisite and waitlist assumptions | Met | Section 3; `PART_A_DESIGN.md` |
| Use AI, but independently review and verify its output | Partial | AI output was checked by tests and mutation checks. The AI's own self-review found real weaknesses (weak concurrency tests, a doc gap). The owner's manual runs found further defects that were then fixed (`AI-USAGE.md`, "Manual-test findings"). A line-by-line human review of the source is **not recorded** and is not claimed |
| Be candid about what AI contributed and what was changed or rejected | Met | `AI-USAGE.md` records accepted/edited/rejected items, including two AI-introduced bugs it fixed |
| No credentials or sensitive data in prompts or submitted records | **Action needed** | A real API key sits in `src/.env` (git-ignored but still on disk). Remove that file before packaging and consider rotating the key. No key appears in any other file |
| Prioritize correct capacity/queue behavior and focused tests over feature count | Partial | Core behavior is well tested (30 tests). The extras (Part B, extra CLI commands) add surface area beyond the one-slice brief; they are labeled optional |
| Submit everything together so the work can be run and reviewed | Pending | Exclude `.venv`, `.pytest_cache`, `.vscode` and `src/.env` when packaging |

## 5. Scope-boundary check

| Boundary (from the PDF) | Result |
|---|---|
| One offering only | Respected |
| No frontend, catalog, payments, identity integration, multi-term, deployment, new database | Respected. The terminal CLI is not a frontend; the in-memory store is not a database. Part B uses a local **demo** identity stub, not an identity integration, and no FastAPI was added |
| No configurable policy engine | Respected |
| Minimal service/CLI fallback when no starter | Used |
| Part B (LangGraph assistant, Groq model) | **Beyond the brief.** Optional, separately documented, clearly labeled; a reviewer may weigh it as extra scope |

## 6. Test evidence

Run 2026-12-05, Python 3.12.6, with `GROQ_API_KEY` removed from the environment:

| Scope | Command | Result |
|---|---|---|
| Part A (required scope) | `.venv\Scripts\python -m pytest -q --ignore=tests/agent` | 30 passed |
| Part B (optional) | `.venv\Scripts\python -m pytest -q tests/agent` | 33 passed |
| All | `.venv\Scripts\python -m pytest -q` | 63 passed, 0 failed |

Not covered by automated tests (checked manually only): the Part A interactive CLI, the Part B chat loop, and live Groq intent classification.

## 7. Known limitations and open items

- No starter project, so "reuse the starter's models, persistence and locking" could not be demonstrated.
- In-memory state; the lock is process-local; repository write methods are unlocked and must be reached only through the service.
- A learner removed while enrolled cannot be dropped; waitlisted learners cannot leave the waitlist (no spec for either).
- The interactive CLI's `update_learner` / `add_learner` write learner records directly (single-user demo only).
- Part B: demo identity only; pending confirmations are in memory; live model accuracy is only spot-checked.
- **Before submitting:** remove `src/.env`; add your own review notes to `AI-USAGE.md`; supply the official rubric if one exists.
