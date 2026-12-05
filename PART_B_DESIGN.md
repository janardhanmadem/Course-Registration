# Part B Design: AI Course Registration Assistant (optional)

Part B is an **optional extension**, not required by the original assessment. It is implemented in `src/course_waitlist/agent/`. Part A never imports it and its tests run without LangGraph, Groq or any credentials.

## LangGraph workflow (animated)

![Animated LangGraph workflow: validate_input, interpret, prepare_confirmation, confirm, run_tool, END](docs/workflow-langgraph.svg)

The diagram shows the graph built in `src/course_waitlist/agent/graph.py`. The highlight follows a write request (enroll or drop); dashed arrows show direction. It is a plain SVG with CSS animation only, so it plays in a browser view of this page.

| Node | What it does | Next |
|---|---|---|
| `validate_input` | Message guardrail (text, 1 to 500 characters) | `interpret`, or `END` if invalid |
| `interpret` | The LLM picks one allowed intent; the intent guardrail checks it | `prepare_confirmation` for enroll/drop, `run_tool` for read-only, `END` on a bad intent or model failure |
| `prepare_confirmation` | Creates the `action_id` and the expiry time (runs once, before the pause) | `confirm` |
| `confirm` | Calls `interrupt()`; the graph stops and `send()` returns `PENDING_CONFIRMATION`. `resume()` continues with `Command(resume=...)` | `run_tool` only on a matching, unexpired confirm; otherwise `END` (`CANCELLED`) |
| `run_tool` | Calls the Part A tool, then the result and claims guardrails, then builds the reply | `END` |

`MemorySaver` keeps the paused state, keyed by a server-made `thread_id` tied to the learner who started the request. Nothing is written on any path that reaches `END` without passing `run_tool`.

## Responsibilities
| Piece | Role |
|---|---|
| LLM (Groq) | Classifies the message into one allowed intent (+ optional course code). Nothing else. |
| LangGraph | One workflow: validate -> interpret -> validate intent -> (read tool) or (confirm -> tool) -> reply. |
| Guardrails (`guardrails.py`) | Plain code: message shape/length, intent allowlist, argument format, identity check, tool-result shape, reply-claim check. |
| HITL | `interrupt()` before every enroll or drop. |
| Part A `RegistrationService` | Sole authority for eligibility, capacity, duplicates, order, promotion. |
| `TrustedContext` | Learner identity from the application. **A local demo stub (`--as alice`), not authentication.** |

## Intents and tools (allowlisted 1:1)
| Intent | Tool | Part A call | Confirmation |
|---|---|---|---|
| CHECK_OFFERING_STATUS | get_offering_status | `offering_summary` | no |
| CHECK_ELIGIBILITY | check_authenticated_learner_eligibility | `check_eligibility` | no |
| CHECK_WAITLIST_STATUS | get_authenticated_learner_status | `learner_status` | no |
| REQUEST_ENROLLMENT | request_enrollment | `enroll` | **yes** |
| REQUEST_DROP | request_drop | `drop` | **yes** (promotion needs no second one) |

Anything else is rejected as `VALIDATION_FAILURE`. No tool takes a learner id: tools receive the `TrustedContext` only.

## Part A additions (additive, read-only)
`offering_summary`, `check_eligibility`, `learner_status` plus result types in `models.py`. They take the same lock, mutate nothing, and return no other learner's identity. Existing behavior is unchanged (Part A tests still pass).

## Guardrails
- **Input:** text, non-empty, max 500 chars, control characters stripped, before the LLM is called.
- **Intent:** LLM output must be a dict with an allowed intent; unknown keys are rejected; a `learner_id` that differs from the trusted one is refused; course code must match `[A-Za-z0-9_-]{1,32}`.
- **Tool result:** must be the expected tool's `ToolResult`.
- **Reply:** replies are fixed templates built from the Part A status, so the LLM never writes user-visible text (any `response_text` it returns is ignored). `validate_claims` additionally refuses success wording without a successful result and "enrolled" wording for a waitlist outcome.
- **Privacy:** a drop reply says only that "the next eligible waitlisted learner took your seat"; the promoted learner's id is redacted.

## Confirmation and resume
`prepare_confirmation` stores a random `action_id` and an expiry (300 s) in graph state, then `confirm` calls `interrupt()`. Resume requires the matching `action_id` and a `confirm` decision. Otherwise nothing is written: mismatch, expiry, rejection and cancel each end with `CANCELLED`. The thread id is server-generated and bound to the learner who started it, so another learner cannot resume it, and a finished thread cannot be resumed again. After confirmation Part A revalidates current state (tested: a seat taken during the pending window turns an enrollment into a waitlist entry).

State is held by LangGraph's in-memory `MemorySaver`: pending confirmations are lost on restart.

## Model configuration and secrets
`GroqLLM` reads `GROQ_API_KEY` (required), and the model from `COURSE_ASSISTANT_MODEL`, else `GROQ_MODEL`, else a default (`llama-3.3-70b-versatile`, unverified). A `GROQ_BASE_URL` ending in `/openai/v1` is normalized because the SDK appends that path itself. `chat.py` loads a `.env` (project root, `src/`, or cwd) without overriding real environment variables. Temperature is fixed at 0. A missing key raises a clear configuration error. The key is never logged, stored or sent in prompts; only the learner's message is sent to the model, never the learner id. Install with `pip install -e ".[agent,llm]"`.

## Testing
All agent tests use a deterministic `FakeLLM` or a fake Groq client; none needs a key or network. They cover: read-only status; pause then confirm reaching Part A; reject, mismatched id, stale and cross-learner/reused confirmations causing no write; drop with FIFO promotion; ineligible outcome from Part A; revalidation after confirmation; identity override; model success claims ignored/blocked; unsupported and malformed intents; oversized/empty/non-text input never reaching the LLM; LLM failure handled without leaking text; adapter configuration and JSON parsing.

## Limitations and production risks
- **Live Groq use was spot-checked manually only** (5 prompts with `openai/gpt-oss-120b`: status, join, drop, an injection attempt "enroll bob", off-topic), not as an automated test; automated tests use fakes. Intent accuracy is not measured, and prompt injection is mitigated structurally (allowlists, templates, confirmation), not proven.
- Identity is a demo stub. Real deployment needs authentication, and the thread-to-learner binding must come from it.
- In-memory checkpoints and state; single process; Part A's process-local lock applies.
- A mismatched/expired confirmation ends the request; the learner must ask again.
- No rate limiting, logging policy, abuse monitoring or multi-offering support. Only the offering named at startup (`CS101`) is served.
