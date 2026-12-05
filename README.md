# Course Waitlist (Part A: core registration engine)

A small in-memory Python engine for **one course offering**: enrollment, prerequisite checks, FIFO waitlist, drop, and promotion. No web server, database, or LLM. Part B (AI assistant) is not implemented.

- Design: [PART_A_DESIGN.md](PART_A_DESIGN.md) · AI-assisted work record: [AI-USAGE.md](AI-USAGE.md)

## How it works (animated workflow)

The highlight moves through the steps of each request, and the dashed arrows show the direction of flow. Both diagrams are plain SVG files in [docs/](docs/), so they animate in the browser view of this README. If your viewer shows a still image, the steps are still readable.

![Part A workflow: enroll, waitlist, drop and FIFO promotion](docs/workflow-part-a.svg)

## Setup (Python 3.12+)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
```

## Run the demo / tests

```powershell
.venv\Scripts\python -m course_waitlist.cli              # scripted demo
.venv\Scripts\python -m course_waitlist.cli interactive  # type commands yourself
.venv\Scripts\python -m pytest -q                        # tests
```

## Interactive CLI commands

Preloaded data: course `CS101` (capacity 2, prerequisite `MATH1`); learners alice, bob, carol, erin have `MATH1`, dave does not. Data is in memory and resets when you quit.

| Command | Example | What it does |
|---|---|---|
| `enroll` | `enroll CS101 alice`, `enroll alice`, `enroll CS101`, or `enroll` (see prompts below) | Enrolls the learner, or waitlists them if the course is full. Learners missing a prerequisite are refused and the message names what is missing. |
| `drop` | `drop CS101 alice`, `drop alice`, `drop CS101`, or `drop` (see prompts below) | Removes an enrolled learner; the earliest eligible waitlisted learner is promoted. |
| `add_learner` | `add_learner` (then prompts for name and completed prerequisites) | Shows the course list and valid prerequisites, then creates the learner. Unknown prerequisites and existing names are rejected. |
| `update_learner` | `update_learner` (then prompts for name and new completed prerequisites) | Replaces a learner's completed prerequisites (not additive). Refused for unknown learners or prerequisites, and for an enrolled learner if it would remove a required prerequisite. A waitlisted learner who becomes ineligible stays queued but is skipped at promotion. |
| `status` | `status` | Shows the course, seats available, enrolled learners and waitlist. |
| `help` | `help` | Shows the command list with examples. |
| `quit` | `quit` | Exits. |

`enroll` and `drop` ask only for what you did not type (the course list is shown before the `Course:` prompt):

| You type | It asks |
|---|---|
| `drop` | `Course:` then `Learner:` |
| `drop alice` | `Course:` only (the value is taken as the learner) |
| `drop CS101` | `Learner:` only (the value exactly matches the course ID) |
| `drop CS101 alice` | nothing |

A single value is read as the course only if it exactly equals `CS101` (case-sensitive); anything else is read as the learner. More than three words prints the help table.

Sample session:

```
> add_learner
Courses available:
  CS101  (requires: MATH1)
Prerequisite courses you can enter: MATH1
New learner name: janardhan
Completed prerequisites, comma separated (blank for none): MATH1
Added janardhan with ['MATH1']. Eligible for CS101.
> enroll CS101 janardhan
ENROLLED - enrolled [CS101 / janardhan]
> status
Course: CS101  (capacity 2, seats available 1)
  Enrolled: janardhan
  Waitlist: (none)
```

## Behavior example

Capacity 2, prerequisite `MATH1`. alice, bob enroll (`ENROLLED`); carol, erin are `WAITLISTED`; dave (no prerequisite) gets `PREREQUISITE_NOT_MET` and is on no list. If carol loses eligibility and alice drops, carol is skipped but stays queued, erin is promoted (`DROPPED_AND_PROMOTED`); dropping alice again returns `NOT_ENROLLED` with no change.

## Known limitations

- State is in memory and lost on exit.
- The lock is process-local: no protection across multiple processes or machines.
- Learners cannot leave the waitlist (drop applies to enrolled learners only).
- The repository's write methods are unlocked; use `RegistrationService` only.
- The interactive CLI has no automated tests; it was checked manually by piping input.
- One offering only; no persistence, auth, UI, or API.

---

# Part B (optional): AI Course Registration Assistant

**Optional extension, not required by the original assessment.** Part A above is complete and runs without it. Full design, guardrails and limitations: [PART_B_DESIGN.md](PART_B_DESIGN.md).

A chat assistant (LangGraph + Groq LLM) that understands a learner's request and calls the Part A service. The LLM only classifies the intent; Part A decides eligibility, capacity, duplicates, order and promotion. Every enroll or drop is paused for explicit confirmation first. Replies are fixed templates built from Part A's result, so the model can't claim a success that didn't happen.

**Supported requests:** check course status, check your eligibility, check your enrollment/waitlist position (no confirmation); enroll, drop (confirmation required).

### Assistant workflow (animated)

![Part B workflow: guardrails, LLM intent, confirmation, Part A, reply](docs/workflow-part-b.svg)

## Setup and run

```powershell
.venv\Scripts\python -m pip install -e ".[dev,agent,llm]"
$env:GROQ_API_KEY = "your-key"        # never commit a key (or put it in a .env file, below)
# optional: $env:COURSE_ASSISTANT_MODEL = "openai/gpt-oss-120b"
.venv\Scripts\python -m course_waitlist.agent.chat --as alice
```

The chat also loads a `.env` file from the project folder or `src\` (`GROQ_API_KEY`, optional `GROQ_MODEL`, `GROQ_BASE_URL`); real environment variables win, and `.env` is git-ignored. `--as` picks a **local demo identity** (alice, bob, carol, dave); it is not real authentication. Example:

```
you> can I join the course?
bot> Do you want me to enroll you in CS101? (confirm / cancel)
confirm? (yes/no)> yes
bot> Done: you are now enrolled in CS101.
```

## Tests (no API key or network needed)

```powershell
.venv\Scripts\python -m pytest -q                  # Part A + Part B
.venv\Scripts\python -m pytest -q --ignore=tests/agent   # Part A only
```

Agent tests use a fake model. The live Groq call was checked manually only (see limitations).

## Part B limitations

Demo identity only; in-memory pending confirmations (lost on restart, expire after 5 minutes); single process; one offering; real-model intent accuracy was only spot-checked manually (5 prompts with `openai/gpt-oss-120b`). See [PART_B_DESIGN.md](PART_B_DESIGN.md).

---

## Final test results

Run on 2026-12-05 from the project folder, Python 3.12.6, with `GROQ_API_KEY` removed from the environment (no network access needed):

| Scope | Command | Result |
|---|---|---|
| Part A | `.venv\Scripts\python -m pytest -q --ignore=tests/agent` | 30 passed in 0.23s |
| Part B | `.venv\Scripts\python -m pytest -q tests/agent` | 33 passed in 0.36s |
| All | `.venv\Scripts\python -m pytest -q` | 63 passed in 0.92s, 0 failed |

Not covered by automated tests (checked manually only): live Groq intent classification and the classifier prompt wording, the Part B terminal chat loop, and the Part A interactive CLI. See [AI-USAGE.md](AI-USAGE.md) for the record.
