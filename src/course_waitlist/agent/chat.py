"""Terminal chat for the optional assistant.

Run:  python -m course_waitlist.agent.chat --as alice
Needs GROQ_API_KEY in the environment. The --as learner is a LOCAL DEMO identity
stub, not authentication."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from course_waitlist import InMemoryRepository, Learner, Offering, RegistrationService

from .graph import Assistant
from .llm import GroqLLM, LLMConfigurationError
from .schemas import ReplyKind, TrustedContext


def load_dotenv(path: Path) -> bool:
    """Minimal .env reader: KEY=VALUE lines; existing environment wins; values are never printed."""
    if not path.is_file():
        return False
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.removeprefix("export ").strip()
        value = value.strip().strip("\"'")
        if key and value:
            os.environ.setdefault(key, value)
    return True


def main() -> None:
    here = Path(__file__).resolve()
    for candidate in (here.parents[3] / ".env", here.parents[2] / ".env", Path.cwd() / ".env"):  # root, src/, cwd
        if load_dotenv(candidate):
            break
    parser = argparse.ArgumentParser(prog="course_waitlist.agent.chat")
    parser.add_argument("--as", dest="learner", default="alice", help="demo learner identity")
    args = parser.parse_args()

    offering = Offering("CS101", capacity=2, prerequisite_ids=frozenset({"MATH1"}))
    repo = InMemoryRepository(offering)
    for lid, done in [("alice", {"MATH1"}), ("bob", {"MATH1"}), ("carol", {"MATH1"}), ("dave", set())]:
        repo.add_learner(Learner(lid, set(done)))
    try:
        llm = GroqLLM()
    except LLMConfigurationError as exc:
        sys.exit(f"Configuration error: {exc}")
    assistant = Assistant(llm, RegistrationService(repo), offering.offering_id)
    try:
        ctx = TrustedContext(args.learner)
    except ValueError as exc:
        sys.exit(str(exc))
    if repo.get_learner(ctx.learner_id) is None:
        sys.exit(f"Unknown demo learner {args.learner!r}. Choose alice, bob, carol or dave.")

    print(f"Signed in (demo identity) as {ctx.learner_id}. Type a request, or 'quit'.")
    while True:
        try:
            line = input("you> ")
        except EOFError:
            break
        if line.strip().lower() in ("quit", "exit"):
            break
        reply = assistant.send(line, ctx)
        print("bot>", reply.text)
        if reply.kind == ReplyKind.PENDING_CONFIRMATION:
            answer = input("confirm? (yes/no)> ").strip().lower()
            reply = assistant.resume(reply.thread_id, reply.action_id, answer in ("y", "yes"), ctx)
            print("bot>", reply.text)


if __name__ == "__main__":
    main()
