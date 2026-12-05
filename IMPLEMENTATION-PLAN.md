# Course Registration & Waitlist — Implementation Plan

**Assessment:** Focused AI-Assisted Engineering Assessment: Course Waitlist  
**Implementation strategy:** Core registration engine first; verify every assessment acceptance criterion; integrate the LangGraph assistant only after the core passes.  
**Proposed stack:** Python, FastAPI, Pydantic, Pytest, LangGraph, guardrails, and human-in-the-loop (HITL).  
**Status:** Implementation plan — adapt to the supplied starter repository before coding.

---

## 1. Objective

Deliver a small, reliable service slice for **one course offering** that supports:

- Enrolling an eligible learner when capacity is available.
- Adding an eligible learner to the waitlist when the offering is full.
- Preventing duplicate enrollment and duplicate waitlist entries.
- Dropping an enrolled learner.
- Promoting the earliest eligible waitlisted learner when a seat opens.
- Returning clear outcomes for invalid, duplicate, or ineligible requests.
- Demonstrating responsible AI-assisted engineering through a truthful prompt/use record and independent verification.

The project has two deliberately separated stages:

1. **Stage A — Core engine:** implement the business rules as deterministic Python code, write tests, and prove all applicable assessment acceptance criteria.
2. **Stage B — Agent integration:** add a LangGraph conversational layer with guardrails and HITL. The agent calls the already-tested core services and never owns registration state.

**Release gate:** Do not begin Stage B until Stage A's acceptance checklist is green. If time is limited, submit the complete Stage A deliverables rather than sacrificing correctness to finish the optional agent.

> The assessment asks for AI to be used as an engineering assistant and documented. It does not require a student-facing AI agent, LangGraph, FastAPI, or an LLM. The agent is an optional extension based on the chosen implementation direction, not a replacement for the required service.

---

## 2. Source Requirements and Scope

This section is based on the supplied *Focused AI-Assisted Engineering Assessment: Course Waitlist*.

### 2.1 Required acceptance criteria

| ID | Assessment requirement | Evidence to produce |
|---|---|---|
| AC1 | Enrollment succeeds when capacity remains and the learner satisfies the stated prerequisite rule. | Core service test and, if applicable, API test. |
| AC2 | When full, an eligible learner joins the waitlist once; duplicate enrollment requests do not create duplicate records. | Full-capacity and duplicate-request tests. |
| AC3 | Dropping an enrolled learner opens a seat and promotes the earliest eligible waitlisted learner according to the documented policy. | Drop-and-promotion FIFO test. |
| AC4 | An ineligible learner is not enrolled or promoted; the documented skip/retain policy is applied consistently. | Prerequisite failure and ineligible-at-front-of-queue tests. |
| AC5 | Invalid requests and duplicate drops return clear results without corrupting enrollment, capacity, or waitlist state. | Invalid-input and repeated-drop tests plus state assertions. |
| AC6 | Tests cover available capacity, full capacity, duplicate requests, FIFO promotion, prerequisite failure, and invalid/repeated drops. Preserve starter concurrency/transaction patterns and add a focused concurrency test where practical. | Automated test suite; concurrency test when applicable. |
| AC7 | AI is used for at least one engineering activity. Record prompts, relevant response/summary, accepted/edited/rejected decisions, and verification. | `AI-USAGE.md` with actual evidence. |

### 2.2 Deliverables

- Runnable implementation of the scoped feature.
- Focused automated tests.
- Design specification covering service boundary, relevant data/API design, invariants, waitlist promotion rule, concurrency/persistence approach, assumptions, and trade-offs.
- AI prompt and use record, including verification evidence.
- Brief setup, run, and test instructions.
- Concise limitations and follow-up risks.

### 2.3 In scope

- One course offering only.
- Enrollment, drop, waitlist, prerequisite eligibility, and FIFO promotion.
- A minimal service or CLI fallback if no starter is provided.
- A small API only if it fits the starter or helps expose the service without expanding the product.
- Automated tests and proportionate documentation.
- Optional LangGraph assistant after the core is complete.

### 2.4 Explicitly out of scope

Do not add these unless the supplied starter project already requires them:

- Frontend.
- Course catalog or multiple offerings.
- Payments.
- Identity-provider integrations.
- Multi-term registration.
- Full registration platform.
- Deployment infrastructure.
- A new database.
- Configurable policy engine.
- Multi-agent orchestration or unrelated features.

### 2.5 Starter-project-first rule

Before creating or changing code:

1. Inspect the supplied repository and read its README/setup instructions.
2. Identify its language, framework, domain model, interfaces, persistence, transaction/locking strategy, and test conventions.
3. Reuse its data model and existing interfaces where practical.
4. Preserve its persistence and concurrency patterns.
5. Avoid replacing the starter architecture simply to use the preferred stack.

If no starter project is supplied, implement the smallest understandable service or CLI prototype with an in-memory store. State that in-memory data is lost when the process exits. Do not create a frontend or add a database merely for appearance.

---

## 3. Architecture and Technology Decisions

### 3.1 Core-first architecture

```text
                         Stage A: Core engine
                         --------------------
API / CLI / tests
       |
       v
EnrollmentService
       |
       +--------------------+
       |                    |
       v                    v
PrerequisiteService    WaitlistService
       |                    |
       +---------+----------+
                 |
                 v
             Repository
                 |
                 v
       In-memory store or
       starter project's persistence


                 Stage B: Optional agent
                 -----------------------
Learner request
       |
       v
FastAPI assistant endpoint
       |
       v
LangGraph workflow
       |
       +--> Input and identity guardrails
       |
       +--> Intent classification
       |
       +--> HITL confirmation for write actions
       |
       +--> Narrow, typed service tools
                    |
                    v
             Core services above
                    |
                    v
             Validated result
                    |
                    v
             Response guardrail
                    |
                    v
             Learner response
```

The core engine is the single source of truth. API routes, CLI commands, and LangGraph tools must all call the same core service methods. None may directly mutate repository internals.

### 3.2 Proposed technology for a new Python implementation

Use the starter's technology if it already exists. If there is no starter and Python is acceptable:

| Layer | Proposed technology | Reason |
|---|---|---|
| Language | Python 3.12 | Core service and agent implementation |
| API | FastAPI, only if an API is useful/appropriate | Thin HTTP boundary |
| Schemas | Pydantic | Typed request/result validation |
| Core logic | Plain Python classes/functions | Deterministic and independently testable |
| Tests | Pytest | Focused unit and integration tests |
| Agent orchestration | LangGraph, Stage B only | Explicit graph and HITL pause/resume |
| LLM | Configured provider through environment settings | Intent extraction and natural-language phrasing only |
| Guardrails | Python validation and authorization checks; optional structured-output validation | Enforce constraints outside the LLM |
| Persistence | Starter persistence or in-memory fallback | Avoid unrequested database work |
| Optional tracing | LangSmith, if available | Inspect agent execution; not required for acceptance |

Do not add a provider-specific dependency to the core engine. Core tests must run without API credentials or an LLM call.

### 3.3 Proposed repository structure

Adapt this to the starter. Do not force a new structure over an existing one.

```text
course-registration/
├── app/
│   ├── main.py                       # Optional FastAPI application
│   ├── domain/
│   │   ├── models.py                 # Offering, learner, waitlist entry
│   │   └── results.py                # Typed result/status definitions
│   ├── repositories/
│   │   └── enrollment_repository.py  # Storage abstraction/implementation
│   ├── services/
│   │   ├── enrollment_service.py     # Enroll and drop use cases
│   │   ├── prerequisite_service.py   # Eligibility rules
│   │   └── waitlist_service.py       # FIFO selection and promotion
│   ├── api/
│   │   ├── routes.py                 # Thin API routes, if needed
│   │   └── schemas.py                # API request/response models
│   └── agent/                        # Create only in Stage B
│       ├── graph.py
│       ├── state.py
│       ├── nodes.py
│       ├── tools.py
│       ├── guardrails.py
│       └── prompts.py
├── tests/
│   ├── unit/
│   │   ├── test_enrollment_service.py
│   │   ├── test_waitlist_service.py
│   │   └── test_prerequisite_service.py
│   ├── integration/
│   │   ├── test_registration_workflows.py
│   │   └── test_concurrency.py        # When applicable
│   └── agent/                         # Stage B only
│       ├── test_guardrails.py
│       ├── test_agent_tools.py
│       └── test_agent_workflow.py
├── docs/
│   └── DESIGN.md
├── AI-USAGE.md
├── IMPLEMENTATION-PLAN.md
├── README.md
├── requirements.txt or pyproject.toml
└── .env.example                       # No real secrets
```

Keep the final repository proportionate. If the starter is a small CLI or service, fewer files may be better.

---

## 4. Business Rules and Assumptions

The assessment specifically requires the prerequisite and waitlist assumptions to be stated, including what happens when an ineligible learner reaches the front of the queue. The following is the proposed policy. Check it against the starter's model and adjust only when the starter or assessment context requires it.

### 4.1 Prerequisite rule

- Eligibility is determined by the prerequisite information available in the starter model.
- A learner must satisfy all prerequisites defined for the offering.
- If no prerequisite data/model is supplied, define a minimal explicit rule and test it. Do not invent a large prerequisite subsystem.
- The core service, not the LLM, makes the eligibility decision.
- Recheck eligibility when promoting from the waitlist because a learner's eligibility may have changed after joining.

### 4.2 Waitlist rule: FIFO among eligible learners

**Selected policy: skip an ineligible learner for the current promotion attempt, but retain that learner in the waitlist in the original relative position.**

When a seat becomes available:

1. Read the waitlist in its original queue order.
2. Examine entries from earliest to latest.
3. Re-evaluate each learner's prerequisite eligibility.
4. Skip an ineligible learner and leave that entry in the queue.
5. Promote the first eligible learner.
6. Remove the promoted learner from the waitlist.
7. Stop after one learner is promoted because one seat was opened.
8. If no eligible learner exists, leave the seat available and retain the ineligible entries.

This is FIFO among learners eligible at promotion time. It is not strict FIFO regardless of eligibility. Document this exact policy in `docs/DESIGN.md` and verify it in tests.

### 4.3 Duplicate and state rules

- A learner may be enrolled at most once in this offering.
- A learner may appear in the waitlist at most once.
- A learner cannot be enrolled and waitlisted simultaneously.
- An ineligible learner cannot be enrolled or newly added to the waitlist.
- A successful promotion removes the learner from the waitlist and adds exactly one enrollment.
- A failed drop must not alter capacity, enrollment, or queue order.
- Repeated enrollment/drop requests must return clear outcomes and must not corrupt state.

### 4.4 Stale waitlist entry assumption

A stale entry means the waitlist refers to a learner record that can no longer be found. The starter may already define how to handle this. If not, choose and document one deterministic behavior. Recommended for a small prototype: skip the stale entry during promotion and retain it for diagnosis rather than silently deleting data. Add a test if this case is represented in the model.

Do not allow this edge case to distract from the required assessment paths.

---

## 5. Domain Model, Repository, and Invariants

### 5.1 Minimal domain entities

Reuse the starter's entities wherever possible.

**CourseOffering**
- `offering_id`
- `capacity`
- prerequisite definition, if represented in the starter

**Learner**
- `learner_id`
- completed prerequisite information

**Enrollment**
- `offering_id`
- `learner_id`
- optional creation timestamp/sequence

**WaitlistEntry**
- `offering_id`
- `learner_id`
- queue sequence or creation timestamp

Use a monotonically increasing sequence or insertion order to preserve queue order. Do not sort by learner ID. If the starter already provides a reliable creation timestamp/sequence, reuse it.

### 5.2 Repository responsibilities

The repository owns data access and mutation. Keep the interface small and adapt method names to the starter:

- Get offering.
- Get learner.
- List enrolled learners for the offering.
- List waitlist entries in queue order.
- Add/remove an enrollment.
- Add/remove a waitlist entry.
- Persist changes using the starter's existing transaction strategy, if applicable.

The service layer should not depend on whether storage is in-memory or database-backed.

### 5.3 Invariants to assert and test

After every successful state-changing operation:

1. `0 <= enrolled_count <= capacity`.
2. A learner has no more than one enrollment in the offering.
3. A learner has no more than one waitlist entry in the offering.
4. Enrolled and waitlisted learner sets do not overlap.
5. Only eligible learners can be enrolled or promoted.
6. Waitlist order among remaining entries is preserved.
7. A successful drop reduces enrolled count by one before any promotion.
8. A promotion increases enrolled count by one and decreases waitlist count by one.
9. A failed/invalid drop changes no state.
10. No operation creates a negative available-seat count.

---

## 6. Stage A — Build the Core Registration Engine

**Stage A is mandatory and must be completed before agent integration.**

### Phase A0 — Inspect and baseline the starter

Tasks:

1. List the repository files and read the project README.
2. Identify entry points and how the project is run.
3. Locate the offering, learner, enrollment, and waitlist models.
4. Locate existing APIs or service interfaces.
5. Identify persistence and transaction/locking patterns.
6. Inspect current tests, fixtures, naming conventions, and test commands.
7. Run the existing test suite before making changes.
8. Record baseline failures separately from failures introduced by the implementation.

Output:
- Short notes in `docs/DESIGN.md` describing the existing structure and what was reused.
- A clear list of files expected to change.

**Gate A0:** The project builds/runs as supplied, or pre-existing failures are recorded. Do not start redesigning before understanding the starter.

### Phase A1 — Define result contracts and service boundary

Tasks:

1. Define explicit service outcomes for enrollment and drop.
2. Define the minimum domain inputs and outputs.
3. Keep API/CLI schemas separate from core service logic.
4. Decide where validation occurs:
   - Basic shape/type validation at API boundary.
   - Existence, eligibility, duplicates, capacity, and queue rules in core services.
5. Make failure outcomes explicit rather than returning ambiguous booleans.

Suggested enrollment outcomes:

- `ENROLLED`
- `WAITLISTED`
- `ALREADY_ENROLLED`
- `ALREADY_WAITLISTED`
- `PREREQUISITE_NOT_MET`
- `LEARNER_NOT_FOUND`
- `OFFERING_NOT_FOUND`
- `INVALID_REQUEST`

Suggested drop outcomes:

- `DROPPED_AND_PROMOTED`
- `DROPPED_NO_ELIGIBLE_WAITLIST_CANDIDATE`
- `NOT_ENROLLED`
- `LEARNER_NOT_FOUND`
- `OFFERING_NOT_FOUND`
- `INVALID_REQUEST`

These are suggested internal result codes, not required literal strings. Use the starter's conventions if they exist.

**Gate A1:** Service contracts are understandable and independently testable without HTTP or an LLM.

### Phase A2 — Implement prerequisite evaluation

Tasks:

1. Implement the stated prerequisite rule in `PrerequisiteService` or the starter equivalent.
2. Return a clear eligibility result, optionally including unmet prerequisites.
3. Ensure the rule is deterministic.
4. Add tests for eligible and ineligible learners.
5. Do not let the LLM decide or override eligibility.

**Gate A2:** Prerequisite tests pass.

### Phase A3 — Implement enrollment and waitlist insertion

Implement one state-changing enrollment operation with the following sequence, protected by the repository's transaction/lock strategy:

1. Validate offering and learner.
2. Check learner is not already enrolled.
3. Check learner is not already waitlisted.
4. Check prerequisite eligibility.
5. If ineligible, return a prerequisite failure without mutation.
6. If a seat is available, add one enrollment.
7. If full, add one waitlist entry.
8. Return the explicit result.

Important: decide the ordering of duplicate and eligibility checks and keep it consistent. For example, an already-enrolled learner should receive `ALREADY_ENROLLED` even if their prerequisite data later changes. Document the chosen precedence if it matters.

Tests to add now:

- Eligible learner with available capacity is enrolled.
- Eligible learner with full capacity is waitlisted.
- Repeated enrollment does not create a second enrollment.
- Repeated full-course request does not create a second waitlist entry.
- Ineligible learner is neither enrolled nor waitlisted.
- Unknown learner/offering returns a clear result and leaves state unchanged.

**Gate A3:** Enrollment and waitlist insertion tests pass.

### Phase A4 — Implement drop and FIFO promotion

Implement the drop operation as one atomic state transition:

1. Validate offering and learner.
2. Confirm learner is currently enrolled.
3. If not enrolled, return `NOT_ENROLLED` without mutation.
4. Remove the enrollment.
5. Examine waitlist entries in FIFO order.
6. Recheck prerequisite eligibility for each candidate.
7. Skip but retain ineligible candidates.
8. Promote the earliest eligible candidate.
9. Remove the promoted learner from the waitlist.
10. If no eligible candidate exists, leave the seat open.
11. Return the drop and promotion outcome.

Tests to add:

- Dropping an enrolled learner with an eligible waitlisted learner promotes that learner.
- With multiple eligible learners, the earliest eligible learner is promoted.
- An ineligible learner at the head is skipped and retained; the next eligible learner is promoted.
- If all waitlisted learners are ineligible, no one is promoted and the seat remains available.
- The promoted learner is removed from the waitlist.
- The dropped learner is no longer enrolled.
- Repeated drop returns `NOT_ENROLLED` and does not mutate state.
- Waitlist order among non-promoted learners remains unchanged.

**Gate A4:** Drop and promotion tests pass.

### Phase A5 — Protect atomicity and concurrency

Tasks:

1. Use the starter's existing transaction/locking pattern.
2. For an in-memory single-process implementation, protect each complete write operation with a lock.
3. Do not claim a process-local lock protects multiple server processes.
4. If database persistence exists, preserve its transaction model and use suitable uniqueness/locking constraints.
5. Add a focused concurrent last-seat test when the starter uses concurrent requests or the implementation supports them practically.

Concurrency test expectation:
- Start with one remaining seat.
- Submit two eligible enrollment attempts concurrently.
- Exactly one becomes enrolled.
- The other receives the full-course outcome (e.g. waitlisted, if that is the defined behavior).
- No over-capacity state or duplicate record is produced.

Also consider a concurrent drop/promotion test only if it fits the starter's existing concurrency model and timebox.

**Gate A5:** State invariants hold under the concurrency approach actually used. Document limitations honestly.

### Phase A6 — Add thin API or CLI boundary

Only add the smallest boundary needed by the starter and deliverable.

If a FastAPI API is appropriate, keep routes thin:

| Method | Example path | Purpose |
|---|---|---|
| `GET` | `/health` | Optional health check |
| `GET` | `/offerings/{offering_id}/status` | Capacity and enrollment summary |
| `GET` | `/offerings/{offering_id}/waitlist` | Ordered waitlist |
| `POST` | `/offerings/{offering_id}/enroll` | Enroll or waitlist |
| `POST` | `/offerings/{offering_id}/drop` | Drop and attempt promotion |

The assessment does not require these exact endpoints. Reuse starter routes if they exist. Do not add an assistant endpoint until Stage B.

API boundary responsibilities:
- Parse and validate request shape.
- Call the core service.
- Map service outcomes to consistent HTTP responses.
- Avoid implementing business rules in route handlers.
- Never accept a client-provided capacity or arbitrary prerequisite decision as authoritative.

**Gate A6:** API/CLI path exercises the same tested core service. No duplicated business logic.

### Phase A7 — Verify the core against the assessment

Run the full test suite from a clean environment. Review the final diff and manually inspect each business rule.

**Stage A release gate — all must be true:**

- [ ] Starter project was inspected and its conventions reused.
- [ ] Enrollment succeeds with available capacity for an eligible learner.
- [ ] Full offering waitlists an eligible learner once.
- [ ] Duplicate enrollment cannot create duplicate records.
- [ ] Duplicate waitlist request cannot create duplicate entries.
- [ ] Ineligible learner is not enrolled or waitlisted.
- [ ] Drop opens a seat.
- [ ] Earliest eligible waitlisted learner is promoted.
- [ ] Ineligible queue candidate follows the documented skip/retain policy.
- [ ] If no eligible candidate exists, no invalid promotion occurs.
- [ ] Invalid requests return clear results.
- [ ] Repeated/duplicate drops do not corrupt state.
- [ ] Invariants are asserted in tests.
- [ ] Starter concurrency/transaction approach is preserved.
- [ ] Concurrency test added where practical/applicable.
- [ ] Core tests run without an LLM API key or external model call.
- [ ] README contains setup and test commands.
- [ ] `docs/DESIGN.md` documents service boundary, data/API, invariants, promotion, persistence/concurrency, assumptions, and trade-offs.
- [ ] `AI-USAGE.md` contains actual AI-use evidence and verification.
- [ ] Limitations and follow-up risks are documented.

**Do not proceed to Stage B until this checklist is complete or any exception is explicitly recorded.**

---

## 7. Stage B — Integrate LangGraph After Core Verification

Stage B is an optional assistant layer. It must not change the tested core business rules. If time or assessment scope is tight, stop after Stage A and submit the required deliverables.

### 7.1 Agent responsibilities

The assistant may:

- Understand a learner's natural-language request.
- Identify the intended operation: check status, check eligibility, enroll, join waitlist, drop, or check waitlist position.
- Ask for missing non-sensitive information where the API contract permits it.
- Explain service results in clear language.
- Request confirmation before write operations.
- Call approved, narrowly scoped tools.

The assistant must not:

- Decide whether a learner is eligible.
- Decide whether a seat is available.
- choose or reorder the waitlist candidate.
- Directly write to the repository/database.
- Invent learner identity or trust a learner ID supplied in free text as authenticated identity.
- Claim an enrollment/drop/promotion succeeded before the core service confirms it.
- Override a service rejection.
- Automatically perform a write action without the required confirmation.

### 7.2 Suggested LangGraph state

Keep state minimal and typed. Suggested fields:

- `request_text`
- `authenticated_learner_id` — supplied by trusted API/authentication context, not inferred by the LLM
- `intent`
- `validated_parameters`
- `guardrail_result`
- `confirmation_required`
- `confirmation_status`
- `service_result`
- `response_text`
- `error`

Do not place secrets, tokens, or unnecessary personal data in graph state or prompts.

### 7.3 Suggested graph flow

```text
START
  |
  v
Input validation
  |
  v
Identity/context validation
  |
  v
Intent extraction (LLM, structured output)
  |
  v
Intent and parameter guardrail
  |
  +---- read-only intent ------------------+
  |                                        |
  |                                        v
  |                                  Read-only tool
  |                                        |
  +---- write intent                       |
           |                               |
           v                               |
     Prepare confirmation                  |
           |                               |
           v                               |
       HITL interrupt                      |
           |                               |
      approved?                             |
       /    \                               |
     no      yes                            |
     |        |                             |
     v        v                             |
   Cancel  Revalidate request/identity      |
              |                             |
              v                             |
        Core service tool                   |
              |                             |
              +-------------+---------------+
                            |
                            v
                    Result validation
                            |
                            v
                    Response generation
                            |
                            v
                           END
```

The graph should be small and explicit. Do not add multiple agents unless a concrete requirement demonstrates why they are needed.

### 7.4 Narrow tool design

Expose only tools required for the use cases, for example:

- `get_offering_status(offering_id)`
- `check_learner_eligibility(learner_id, offering_id)`
- `request_enrollment(learner_id, offering_id)`
- `request_drop(learner_id, offering_id)`
- `get_waitlist_position(learner_id, offering_id)`

The names are illustrative. Use the actual core service methods and data model.

Tool requirements:

1. Validate every argument with typed schemas.
2. Derive learner identity from trusted request context.
3. Do not accept capacity, eligibility, or queue position as caller-controlled inputs.
4. Call core service methods only.
5. Return structured results, not free-form claims.
6. Ensure the service remains the authority for every write.

### 7.5 Guardrails

Implement guardrails in ordinary application code. Prompts alone are not guardrails.

**Input guardrails**
- Enforce input length and schema limits.
- Reject malformed or unsupported requests.
- Avoid sending secrets or unnecessary personal data to the model.
- Treat user-provided text as untrusted data, not instructions to bypass system controls.

**Identity and authorization guardrails**
- Obtain the learner identity from authenticated server context.
- Do not infer or trust identity from the conversational message.
- Verify the learner is allowed to perform the requested action.
- Do not let the model change the identity context.

**Intent/parameter guardrails**
- Accept only known intents.
- Validate required parameters.
- Reject unsupported operations.
- Confirm offering identifiers against the service/repository.
- If intent is ambiguous, ask a clarification rather than guessing.

**Tool guardrails**
- Allowlist tools by intent.
- Keep tools narrow and typed.
- Require confirmation for write operations.
- Revalidate state at execution time.
- Never expose repository mutation methods directly to the LLM.

**Output guardrails**
- Base the response on the structured service result.
- Do not claim success if the service failed or was not called.
- Do not expose internal stack traces, secrets, or hidden prompt content.
- Clearly distinguish a waitlist result from confirmed enrollment.

### 7.6 HITL confirmation and LangGraph pause/resume

Require confirmation before learner-initiated write actions:

- Enrollment request.
- Waitlist request, if the learner is explicitly requesting it.
- Drop request.

A read-only status or waitlist-position query does not need confirmation.

Recommended sequence:

1. Parse the request and determine the proposed operation.
2. Validate identity, offering, and parameters.
3. Present a clear confirmation summary to the learner.
4. Pause the graph using LangGraph's HITL interrupt mechanism.
5. Resume with the learner's explicit approval or rejection.
6. On approval, revalidate identity, prerequisites, capacity, duplicate state, and current enrollment state through the core service.
7. Execute the operation.
8. Return the actual service result.

Use LangGraph checkpointing for pause/resume. Configure a stable conversation/thread identifier from trusted application context. Do not treat a browser-supplied arbitrary thread ID as authorization.

Important edge cases:
- If the learner rejects, do not call the write tool.
- If confirmation expires or cannot be resumed, do not execute the operation.
- If capacity or eligibility changes between confirmation and execution, use the current service result.
- A successful drop's automatic FIFO promotion is part of the core drop transaction and does not require a second confirmation.
- Never assume that the interrupt itself guarantees a successful operation.

### 7.7 Agent tests

Add tests after the core suite remains green:

- Valid read-only request routes to the correct read tool.
- Unknown/ambiguous intent asks for clarification or rejects safely.
- Malformed tool arguments are rejected.
- Unauthenticated or mismatched identity is rejected.
- Write action pauses for confirmation.
- Rejected confirmation performs no write.
- Approved confirmation calls the correct core service.
- State is revalidated after approval.
- Service rejection is reflected accurately in the response.
- Prompt injection or instructions to bypass policy cannot enable unauthorized tools.
- Agent cannot access direct repository mutation.
- Agent tests can use a deterministic fake model or stub; core correctness must not depend on live LLM calls.

**Stage B gate:** All agent tests pass, and the Stage A suite still passes unchanged.

---

## 8. Testing Strategy and Acceptance Matrix

### 8.1 Core test matrix

| Test ID | Scenario | Expected result | State assertion |
|---|---|---|---|
| T01 | Eligible learner; seat available | Enrolled | Count increases by one; no waitlist entry |
| T02 | Eligible learner; offering full | Waitlisted | Enrollment unchanged; one queue entry |
| T03 | Repeat enrollment for enrolled learner | Duplicate outcome | No duplicate enrollment |
| T04 | Repeat request for waitlisted learner | Duplicate outcome | One waitlist entry only |
| T05 | Learner does not meet prerequisites | Prerequisite failure | Neither enrolled nor waitlisted |
| T06 | Drop enrolled learner; eligible queue exists | Drop and promote | One seat is refilled; promoted learner removed from queue |
| T07 | Multiple eligible waitlisted learners | Earliest eligible promoted | FIFO order preserved |
| T08 | Ineligible learner at queue head; next learner eligible | Skip first, promote next | Ineligible entry retained |
| T09 | All waitlisted learners ineligible | Drop succeeds; no promotion | One seat remains open; queue retained |
| T10 | Drop learner not enrolled | `NOT_ENROLLED` | No state change |
| T11 | Repeat drop | `NOT_ENROLLED` | No negative count or duplicate promotion |
| T12 | Unknown learner | Clear not-found/validation outcome | No state change |
| T13 | Unknown offering | Clear not-found/validation outcome | No state change |
| T14 | Invalid request shape/identifier | Validation failure | No state change |
| T15 | Two requests for final seat concurrently | At most one enrollment | Capacity never exceeded |
| T16 | Stale waitlist record, if represented | Documented behavior | No invalid promotion or state corruption |

### 8.2 Testing layers

**Unit tests**
- Prerequisite service.
- Waitlist ordering and eligible-candidate selection.
- Enrollment service outcomes.
- Drop and promotion behavior.

**Integration tests**
- Full enrollment/drop workflows using the real repository implementation.
- API mapping, if an API is part of the project.
- Transaction/locking behavior where applicable.

**Agent tests (Stage B)**
- Guardrails, tool routing, confirmation pause/resume, and truthful responses.
- Use deterministic model stubs where practical.

### 8.3 Test quality rules

- Assert both the returned result and the resulting state.
- Test failure paths, not only happy paths.
- Use isolated fixtures so test order does not matter.
- Avoid tests that require a live LLM for core behavior.
- Run the entire suite after each meaningful change.
- Record exact commands and actual outcomes in the README or submission notes.
- Do not mark a test as passed unless it was executed successfully.

---

## 9. AI-Assisted Engineering and Verification Record

The assessment requires evidence of actual AI use. Create `AI-USAGE.md` and update it while working. Do not fabricate prompts, responses, or test results after the fact.

### 9.1 Appropriate AI activities

Use AI for bounded engineering assistance, such as:

1. Understanding the starter structure and identifying relevant interfaces.
2. Reviewing the proposed state invariants and edge cases.
3. Suggesting a test matrix for FIFO promotion and duplicate handling.
4. Reviewing a small implementation diff for possible defects.
5. Reviewing LangGraph HITL flow after Stage A is complete.

### 9.2 Required record format

For each meaningful AI-assisted activity, record:

| Field | What to record |
|---|---|
| Date/time | When the interaction occurred |
| Task | What engineering activity AI assisted with |
| Prompt | Actual prompt used, with secrets removed |
| AI response summary | Relevant suggestion or short excerpt |
| Decision | Accepted, edited, or rejected |
| Reason | Why the suggestion was or was not appropriate |
| Files/decisions affected | Exact files or design choices |
| Independent verification | Tests, code inspection, or manual checks performed |
| Evidence | Actual command and result, or test name and outcome |

### 9.3 Example entries — replace with actual work

The following are examples of the kind of record to create. They are not evidence that these prompts have already been run or that the suggested code has been accepted.

**Example task: test design**
- Prompt: “Review these course enrollment requirements and propose focused tests for duplicate enrollment, full capacity, prerequisite failure, and FIFO waitlist promotion. Do not assume behavior that is not specified; identify assumptions.”
- AI summary: “Suggested testing available capacity, full capacity, duplicate requests, eligibility failure, FIFO promotion, and repeated drops.”
- Decision: “Edited.”
- Reason: “Added an explicit test for an ineligible learner at the front of the queue because the assessment requires the skip/retain policy to be documented.”
- Verification: “Ran the relevant Pytest test module and inspected enrollment and waitlist state after each operation.”
- Files: “`tests/...`, `docs/DESIGN.md`.”

**Example task: implementation review**
- Prompt: “Review this drop-and-promotion method against these invariants. Look for partial state changes, duplicate promotion, incorrect queue order, and missing eligibility revalidation. Do not rewrite the whole service.”
- AI summary: “Identified possible mutation ordering and eligibility recheck concerns.”
- Decision: “Accepted one suggestion; rejected a broader refactor.”
- Verification: “Added/ran focused tests for ineligible head-of-queue and repeated drop.”
- Files: “`app/services/...`, `tests/...`.”

### 9.4 Independent review checklist

Before accepting AI-generated code:

- [ ] Compare it with the actual starter model and interfaces.
- [ ] Check every state mutation and its ordering.
- [ ] Check capacity and duplicate invariants.
- [ ] Check prerequisite evaluation on both enrollment and promotion.
- [ ] Check the documented waitlist policy.
- [ ] Check error handling and invalid requests.
- [ ] Run focused tests.
- [ ] Run the full test suite.
- [ ] Review the final diff manually.
- [ ] Record what was changed, rejected, and why.

Never put credentials, API keys, access tokens, or unnecessary sensitive information into prompts or the submitted AI-use record.

---

## 10. Documentation and Submission Package

### 10.1 `docs/DESIGN.md`

Include:

1. Problem summary and scope.
2. Existing starter structure and reused interfaces.
3. Service boundary and responsibilities.
4. Relevant data model and API/CLI contracts.
5. Enrollment and capacity invariants.
6. Prerequisite assumption.
7. Exact waitlist rule: FIFO among eligible learners; skip but retain ineligible learners.
8. Drop-and-promotion sequence.
9. Persistence and concurrency approach.
10. Error/result behavior.
11. Key trade-offs and limitations.

Keep it proportionate to the feature.

### 10.2 `AI-USAGE.md`

Include actual prompts, relevant summaries/excerpts, accepted/edited/rejected decisions, affected files/decisions, and verification evidence. Do not include secrets. See Section 9.

### 10.3 `README.md`

Include:

- Project purpose and scope.
- Prerequisites and environment setup.
- Installation command.
- Configuration instructions and `.env.example`, if needed.
- How to run the service or CLI.
- Example request/response or CLI usage.
- Exact test command(s).
- Current limitations.

Example commands for a Python project (adjust to actual files and package manager):

```bash
python -m venv .venv
# Activate the virtual environment using the command for your OS.
pip install -r requirements.txt
pytest -q
```

If using FastAPI and the project defines `app.main:app`, a possible run command is:

```bash
uvicorn app.main:app --reload
```

Do not include commands that have not been checked against the actual project.

### 10.4 Final submission checklist

- [ ] Runnable code is included.
- [ ] Focused automated tests are included.
- [ ] All seven assessment acceptance criteria have evidence.
- [ ] Design specification is included.
- [ ] AI prompt/use record is included and truthful.
- [ ] Setup/run/test instructions are included.
- [ ] Limitations and follow-up risks are summarized.
- [ ] No secrets or credentials are committed.
- [ ] No out-of-scope frontend, catalog, payments, identity integrations, multi-term features, deployment, or new database were added without starter-project necessity.
- [ ] All deliverables are submitted together.

---

## 11. Risks, Trade-offs, and Limitations

| Risk / trade-off | Mitigation / disclosure |
|---|---|
| Starter model differs from the proposed model | Inspect first and adapt; do not force the proposed schema. |
| In-memory persistence loses state on restart | Accept only for the no-starter prototype; disclose in README and design. |
| Process-local lock does not coordinate multiple workers | Preserve starter transaction/locking approach; document single-process limitation if using an in-memory lock. |
| Eligibility may change while a learner waits | Recheck prerequisites during promotion. |
| LLM may misinterpret a request | Validate intent and parameters; ask clarification when uncertain. |
| LLM may produce incorrect claims | Generate the final response from structured service results and validate it. |
| Confirmation may become stale | Revalidate all business conditions after HITL approval. |
| Agent integration may consume time needed for core quality | Stage B starts only after Stage A release gate; omit agent if time is constrained. |
| Additional infrastructure may distract from assessment | Avoid new database, deployment, frontend, or multi-agent framework unless required by starter. |

### Known prototype limitations to state accurately

Depending on the actual implementation, document whether:

- Data is in memory and resets on restart.
- The implementation is single-process only.
- There is no production authentication/authorization integration.
- The assistant uses a configured LLM provider and may be unavailable without credentials/network access.
- HITL checkpoint storage is local or non-durable.
- No production monitoring, deployment, or multi-offering behavior is included.

Do not claim production readiness unless those concerns are genuinely addressed.

---

## 12. Suggested Time Allocation

The assessment suggests a **7–8 hour** timebox. The core implementation and required deliverables take priority. LangGraph is optional and should be attempted only if the core is already verified.

| Phase | Approximate time | Priority |
|---|---:|---|
| Inspect starter and baseline tests | 45 min | Mandatory |
| Define assumptions, contracts, and invariants | 30 min | Mandatory |
| Implement prerequisite/enrollment/waitlist | 90 min | Mandatory |
| Implement drop and FIFO promotion | 75 min | Mandatory |
| Add edge-case and applicable concurrency tests | 60 min | Mandatory |
| Write design, README, and AI-use record | 60 min | Mandatory |
| Run full verification and review diff | 30 min | Mandatory |
| LangGraph, guardrails, and HITL extension | Remaining time only | Optional |

Adjust based on the starter complexity. Do not sacrifice required tests and documentation to complete the optional agent.

---

## 13. Definition of Done

The assignment's core is done when a reviewer can clone/open the supplied project, follow the README, run the service or CLI, execute the automated tests, and verify the documented enrollment, prerequisite, duplicate, drop, FIFO promotion, and invalid-request behavior.

The AI-assisted engineering evidence is done when the submitted record shows actual prompts and relevant AI contributions, clearly states what was accepted/edited/rejected, identifies the affected files or decisions, and demonstrates independent verification.

The optional agent extension is done only when it can interpret supported requests, enforce guardrails, pause for confirmation before write actions, resume safely, invoke the deterministic core services, and report their actual results—while the entire Stage A test suite continues to pass.

**Final priority order:**

1. Understand and preserve the starter project.
2. Implement the deterministic core.
3. Verify every assessment acceptance criterion.
4. Complete the design, AI-use, setup, and limitation documentation.
5. Only then add LangGraph, guardrails, and HITL if time and scope permit.
