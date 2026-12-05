# Claude Code Project Instructions
## Course Registration and Waitlist Assessment

This file is the project-wide instruction source for Claude Code. Read it before making changes. The project is being built from scratch because no starter repository was supplied.

The implementation has two clearly separated stages:

- **Part A — Core Course Registration Engine:** mandatory assessment scope.
- **Part B — AI Course Registration Assistant:** optional extension, started only after Part A is complete, tested, and reviewed.

Use the separate prompt files for the step-by-step implementation sequence:
- `PART-A-CLAUDE-CODE-PROMPTS.md`
- `PART-B-CLAUDE-CODE-PROMPTS.md`

Do not combine the two stages or let optional Part B work compromise Part A.

> **Status of this copy (kept in the repository):** Part A and Part B are both implemented and tested. The Part A design document is `PART_A_DESIGN.md` (it was originally planned as `PART_A_DESIGN.md`). The two prompt files named above are working files kept outside this repository, in the parent folder, so they are not included here. The rules below are unchanged.

---

# 1. Overall Objective

Build a small, reliable course-registration feature for one course offering. The core system must support:

- learner enrollment;
- prerequisite validation;
- waitlist placement when the offering is full;
- learner drop;
- FIFO waitlist promotion when a seat opens;
- clear outcomes for invalid, duplicate, and unsuccessful requests.

The assessment is intended to demonstrate sound engineering judgment, task decomposition, review of AI-generated work, and independent verification. It is not a request to build a complete registration platform.

If no starter project is supplied, a small Python service or CLI prototype with an in-memory store is an acceptable implementation.

# 2. Scope Boundaries

## In scope for Part A

- One course offering only.
- Python service/domain logic.
- In-memory repository.
- Enrollment, drop, waitlist, and promotion.
- Prerequisite checks.
- Clear result codes and error handling.
- Atomic state transitions within the process.
- Focused automated tests.
- Minimal CLI demonstration.
- `README.md`, `PART_A_DESIGN.md`, and `AI-USAGE.md`.

## Out of scope unless separately requested

- Frontend or user interface.
- FastAPI or another web server.
- Persistent database or external storage.
- Course catalog or multiple offerings.
- Multiple terms or semesters.
- Payments.
- External identity-provider integration.
- Deployment or cloud infrastructure.
- Configurable policy engine.
- Multi-agent architecture.
- Broad enterprise platform abstractions.

Do not add infrastructure merely because it may be useful in a production system. Keep the implementation proportionate to the assessment.

# 3. Technology and Engineering Standards

## Part A baseline

- Python 3.12 or later.
- `pytest` for automated tests.
- Python standard library wherever practical.
- In-memory state; no database.
- Clear type hints and simple domain models.
- Small modules with single responsibilities.
- Business logic in the service layer, not in CLI code.
- Minimal dependencies.

Do not introduce LangChain, LangGraph, an LLM, agent tools, guardrails, or HITL into the Part A core.

## General coding standards

- Prefer readable, maintainable code over clever abstractions.
- Use descriptive names and explicit result types.
- Validate inputs at service boundaries.
- Keep functions focused.
- Avoid duplicated business rules.
- Avoid unnecessary inheritance and generic frameworks.
- Do not swallow exceptions silently.
- Return clear, predictable errors for expected invalid requests.
- Add comments only where they explain non-obvious decisions.
- Keep tests deterministic and independent of external services.
- Do not add secrets, API keys, passwords, or personal data to source control.
- Do not claim a feature or test is complete unless it has been implemented and verified.

# 4. Part A — Core Business Rules

These rules are authoritative for the core implementation.

1. The system manages one course offering.
2. The offering has a fixed capacity and a set of prerequisite IDs.
3. A learner has an ID and a set of prerequisite IDs they have completed.
4. A learner may be enrolled at most once.
5. A learner may have at most one waitlist entry.
6. A learner cannot be enrolled and waitlisted simultaneously.
7. Only learners who satisfy the prerequisites may enroll or join the waitlist.
8. If capacity is available, an eligible learner is enrolled.
9. If the offering is full, an eligible learner is added once to the FIFO waitlist.
10. When an enrolled learner drops, one seat becomes available and promotion is attempted as part of the same atomic operation.
11. Prerequisites are checked again at promotion time.
12. **Ineligible waitlist policy:** skip an ineligible learner for the current promotion attempt, retain that learner's waitlist entry in its original relative order, and continue scanning for the earliest eligible learner.
13. Remove only the learner who is actually promoted from the waitlist.
14. Invalid requests and repeated drops return clear results and do not corrupt or partially mutate state.
15. Use a process-local lock for state-changing operations.
16. Document that a process-local lock does not provide distributed or multi-process concurrency control.

## Required invariants

- Enrolled learner count never exceeds offering capacity.
- No duplicate learner IDs in the enrolled collection.
- No duplicate learner IDs in the waitlist.
- Enrolled and waitlisted learner sets are disjoint.
- Only eligible learners are enrolled or promoted.
- Failed operations do not partially mutate state.
- Drop and promotion are one atomic state transition.
- The relative FIFO order of waitlist entries that remain queued is preserved.

## Suggested service outcomes

Use explicit result codes or equivalent structured results. Names may vary if they remain clear and consistent.

Examples:
- `ENROLLED`
- `WAITLISTED`
- `ALREADY_ENROLLED`
- `ALREADY_WAITLISTED`
- `PREREQUISITE_NOT_MET`
- `NOT_ENROLLED`
- `DROPPED_AND_PROMOTED`
- `DROPPED_NO_ELIGIBLE_WAITLIST_CANDIDATE`
- `UNKNOWN_LEARNER`
- `UNKNOWN_OFFERING`
- `INVALID_REQUEST`

Do not rely on parsing human-readable messages to determine program behavior.

# 5. Part A — Required Acceptance Tests

The test suite must cover at least:

1. Enrollment succeeds when capacity is available and prerequisites are satisfied.
2. An eligible learner joins the waitlist when the offering is full.
3. Duplicate enrollment requests do not create duplicate enrollment or waitlist records.
4. A learner who does not satisfy prerequisites is neither enrolled nor waitlisted.
5. Dropping an enrolled learner opens a seat and promotes the earliest eligible waitlisted learner.
6. FIFO order is preserved.
7. An ineligible waitlisted learner is skipped but retained, according to the documented policy.
8. Prerequisites are rechecked at promotion time.
9. Invalid drop requests return clear results and do not mutate state.
10. Repeated drops return clear results and do not mutate state.
11. State invariants remain true after successful and unsuccessful operations.
12. If the implementation has a concurrency pattern, preserve it and add a concurrency test where practical.

Run the full test suite after meaningful changes. Report the exact command and actual result.

# 6. Part A — Suggested Project Structure

Keep the project small. A suitable structure is:

```text
course-waitlist/
├── CLAUDE.md
├── PART-A-CLAUDE-CODE-PROMPTS.md   # working file, kept outside this repository
├── PART-B-CLAUDE-CODE-PROMPTS.md   # working file, kept outside this repository
├── pyproject.toml
├── README.md
├── PART_A_DESIGN.md
├── AI-USAGE.md
├── PART_B_DESIGN.md              # create only if Part B is implemented
├── Course-Registration-Rubric-Score.md   # self-assessment against the assessment brief
├── docs/                         # animated workflow SVGs embedded in the README files
├── src/
│   └── course_waitlist/
│       ├── __init__.py
│       ├── models.py
│       ├── repository.py
│       ├── service.py
│       ├── cli.py
│       └── agent/                # optional Part B; Part A never imports it
└── tests/
    ├── test_enrollment.py
    ├── test_drop_and_promotion.py
    ├── test_validation.py
    ├── test_invariants.py
    ├── test_queries.py           # read-only query methods
    └── agent/                    # Part B tests (fake model, no API key)
```

Adjust only when there is a clear implementation reason. Do not create empty layers or modules just to match this example.

# 7. Part A — Implementation Workflow

Use `PART-A-CLAUDE-CODE-PROMPTS.md` and execute one prompt at a time.

Expected sequence:

1. Inspect and plan.
2. Create project skeleton and domain models.
3. Implement in-memory repository and invariants.
4. Implement enrollment.
5. Implement drop and FIFO promotion.
6. Add a minimal CLI demonstration.
7. Audit acceptance criteria.
8. Write `PART_A_DESIGN.md`.
9. Write `AI-USAGE.md` based on actual work.
10. Complete README and final verification.

After each prompt:
- inspect the code diff;
- review whether the implementation follows this file;
- run the relevant tests;
- correct defects before moving to the next prompt.

Do not begin Part B until the Part A completion gate is satisfied.

# 8. Part A — Documentation Requirements

## README.md

Include:
- project purpose and bounded scope;
- Python version and prerequisites;
- setup instructions;
- command to run the demonstration;
- command to run tests;
- a brief behavior example;
- links or references to `PART_A_DESIGN.md` and `AI-USAGE.md`;
- known limitations.

## PART_A_DESIGN.md

Describe the implementation that actually exists:
- scope and service boundary;
- domain model and in-memory data structures;
- enrollment and capacity invariants;
- prerequisite validation;
- FIFO promotion algorithm;
- skip-but-retain policy for ineligible waitlist entries;
- atomicity and process-local locking;
- assumptions and tradeoffs;
- limitations and out-of-scope items.

Do not describe planned or unimplemented behavior as implemented.

## AI-USAGE.md

Record actual AI-assisted engineering work:
- activity performed with AI assistance;
- representative prompts used;
- concise summaries of relevant AI suggestions;
- decisions accepted, edited, or rejected;
- files or design decisions affected;
- independent verification and test evidence.

Do not fabricate prompt history, model responses, decisions, or test results. If a detail was not captured, state that it was not recorded.

# 9. Part A — Completion Gate

Part A is complete only when:

- all assessment acceptance criteria pass;
- focused tests pass;
- the implementation respects all invariants;
- the waitlist policy is documented and tested;
- `README.md`, `PART_A_DESIGN.md`, and `AI-USAGE.md` are complete;
- the final code and test evidence have been reviewed.

If any item is incomplete, report it accurately. Do not start optional Part B implementation until the user has reviewed or approved the Part A result.

---

# 10. Part B — Optional AI Course Registration Assistant

Part B is an optional extension. It is not required for the original assessment's core course-registration acceptance criteria.

Implement Part B only after Part A passes its completion gate and the user chooses to proceed.

Use `PART-B-CLAUDE-CODE-PROMPTS.md` for its sequential workflow.

## Part B objective

Add a conversational assistant that interprets learner requests and invokes the existing Part A service through a narrow, validated interface.

The assistant is an interaction/orchestration layer. It is not the authority for registration policy.

## Recommended responsibilities

- **LLM:** interpret natural-language requests and phrase responses.
- **LangGraph:** orchestrate intent routing, validation, confirmation, tool execution, and response flow.
- **Guardrails:** validate input shape and length, allowed intents, tool arguments, tool results, and response claims.
- **HITL:** obtain explicit confirmation before learner-initiated write operations.
- **Part A service:** authoritative source for eligibility, capacity, duplicates, enrollment, dropping, waitlist placement, FIFO order, and promotion.
- **Trusted application context:** supplies authenticated learner identity.

Use one focused LangGraph workflow. Do not introduce multi-agent orchestration.

## Part B non-negotiable rules

1. The LLM must never decide whether a learner is eligible.
2. The LLM must never decide whether capacity remains.
3. The LLM must never determine duplicate status.
4. The LLM must never choose waitlist order or promotion candidates.
5. The LLM must never mutate repository or application state directly.
6. All writes must go through narrow tools that call Part A service methods.
7. Enrollment and drop requests must require explicit HITL confirmation before mutation.
8. A rejected or cancelled confirmation must not call a write tool.
9. Confirmation must be tied to the exact pending action and validated arguments.
10. After confirmation, Part A must revalidate current state, eligibility, and capacity.
11. Automatic FIFO promotion caused by a confirmed drop does not require a second confirmation.
12. Read-only queries do not require HITL confirmation.
13. Never report success until Part A returns an authoritative successful result.
14. Learner identity must come from trusted application/session context, never from free-form chat text or an LLM-extracted learner ID.
15. Do not expose other learners' private information.
16. Keep Part A independently runnable and testable without an LLM API key or network access.
17. Use fake/stub LLMs for deterministic tests wherever practical.
18. Keep credentials in environment variables or an appropriate secret manager; never hardcode or log them.
19. Do not claim production-grade authentication or security if the prototype uses a local demo identity context.

## Suggested supported intents

Keep the initial intent set narrow:

- `CHECK_OFFERING_STATUS` — read-only offering status.
- `CHECK_ELIGIBILITY` — read-only eligibility check for the authenticated learner.
- `REQUEST_ENROLLMENT` — write operation; confirmation required.
- `REQUEST_DROP` — write operation; confirmation required.
- `CHECK_WAITLIST_STATUS` — read-only authenticated learner status, only if safely supported by the Part A interface.

Reject unsupported requests safely. Do not add arbitrary database access, admin operations, or general-purpose tool execution.

## Suggested narrow tools

Implement only those supported by the actual Part A service interface:

- `get_offering_status`
- `check_authenticated_learner_eligibility`
- `request_enrollment`
- `request_drop`
- `get_authenticated_learner_status`

Each tool must:
- validate its inputs;
- obtain learner identity from trusted context;
- call Part A service methods;
- avoid duplicating business rules;
- return structured results;
- avoid exposing another learner's information.

If Part A lacks a safe read-only method, identify the interface gap and propose the smallest change. Do not bypass the service boundary by accessing repository internals from the agent.

## Part B testing requirements

Test at least:

1. Read-only offering status query.
2. Eligible learner enrollment request pauses for confirmation.
3. Confirmed enrollment reaches the Part A service.
4. Rejected or cancelled enrollment does not mutate state.
5. Drop request pauses for confirmation.
6. Confirmed drop invokes Part A and may trigger FIFO promotion.
7. Ineligible learner outcome is determined by Part A.
8. Model-generated success claims without a successful tool result are rejected.
9. A learner cannot override trusted identity by typing a different learner ID.
10. Unsupported or malformed intents are rejected safely.
11. Part A tests still run without LLM credentials.
12. Agent tests use fake models or stubs and do not require external API calls.

# 11. Part B — Suggested Architecture Flow

```text
Learner message
      |
      v
Trusted application context
(authenticated learner identity)
      |
      v
Input validation / guardrails
      |
      v
LLM intent interpretation
(allowed intents only)
      |
      v
Intent and argument validation
      |
      +------------------------------+
      |                              |
      v                              v
Read-only request              Write request
      |                              |
      v                              v
Read-only Part A tool          HITL confirmation
      |                              |
      |                       Confirm / Reject
      |                              |
      |                       If confirmed only
      |                              |
      |                              v
      |                       Part A write tool
      |                              |
      +---------------+--------------+
                      |
                      v
             Validate authoritative result
                      |
                      v
              Response generation
                      |
                      v
                  Learner
```

The LLM may interpret and explain. It must not bypass validation, confirmation, trusted identity, or Part A service rules.

# 12. Part B — Documentation and Completion Gate

If Part B is implemented, create `PART_B_DESIGN.md` and update `README.md` with a clearly separated optional section.

Document:
- optional status and scope;
- architecture and responsibility boundaries;
- supported intents and tools;
- trusted identity context and prototype limitations;
- guardrails and validation;
- HITL confirmation and resume behavior;
- how the assistant calls Part A;
- model configuration and secret handling;
- fake-model testing strategy;
- limitations and production follow-up risks.

Part B is complete only when:
- all mutations pass through Part A service methods;
- no mutation occurs before explicit confirmation;
- rejection/cancellation causes no mutation;
- the LLM does not make business decisions;
- trusted identity is enforced by the application boundary;
- guardrails validate inputs, tools, results, and response claims;
- tests pass without requiring a live LLM API key;
- Part A remains independently runnable and its tests still pass.

Do not add multi-agent orchestration, a frontend, database, deployment, or production identity integration unless separately requested.

---

# 13. Claude Code Working Agreement

For every task:

1. Read this `CLAUDE.md` and the relevant Part A or Part B prompt file.
2. Work only on the stage requested by the user.
3. Before coding, inspect the existing project state.
4. State a short implementation plan when the task is non-trivial.
5. Make the smallest change that satisfies the requirement.
6. Preserve existing working behavior.
7. Add or update tests with each behavior change.
8. Run tests and relevant commands.
9. Inspect the final diff for unrelated changes, secrets, and scope creep.
10. Summarize files changed, behavior added, tests run, exact results, and known limitations.

## Stop and ask before

- adding a database or external service;
- adding a web framework or frontend;
- changing the fixed waitlist policy;
- changing Part A public service contracts in a way that affects behavior;
- introducing a new major dependency;
- adding a real identity provider;
- adding deployment or cloud infrastructure;
- implementing features outside the bounded scope.

## Final reporting format

At the end of each implementation stage, report:

- **Implemented:** concise list of completed behavior.
- **Files changed:** exact file paths.
- **Tests run:** exact commands.
- **Results:** actual pass/fail counts or error details.
- **Assessment status:** which acceptance criteria are proven, partial, or not implemented.
- **Limitations:** known constraints and risks.
- **Next step:** the next prompt or review gate.

Never claim success based on code inspection alone when a test or executable verification is required.
