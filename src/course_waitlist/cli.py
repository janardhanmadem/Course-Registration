from __future__ import annotations

import sys

from .models import Learner, Offering
from .repository import InMemoryRepository
from .service import RegistrationService


_HELP_ROWS = [
    ("Command", "Example", "What it does"),
    ("enroll", "enroll CS101 alice", "Enroll a learner, or waitlist them if the course is full"),
    ("enroll", "enroll", "Same, but asks for Course and Learner"),
    ("drop", "drop CS101 alice", "Drop a learner; next eligible waitlisted learner is promoted"),
    ("drop", "drop", "Same, but asks for Course and Learner"),
    ("add_learner", "add_learner", "Create a learner (asks name and completed prerequisites)"),
    ("update_learner", "update_learner", "Change a learner's completed prerequisites (asks name, new list)"),
    ("status", "status", "Show course, enrolled learners and waitlist"),
    ("help", "help", "Show this table"),
    ("quit", "quit", "Exit"),
]


def _help_table() -> str:
    widths = [max(len(r[i]) for r in _HELP_ROWS) for i in range(3)]
    rule = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    lines = [rule]
    for n, row in enumerate(_HELP_ROWS):
        lines.append("| " + " | ".join(c.ljust(w) for c, w in zip(row, widths)) + " |")
        if n == 0:
            lines.append(rule)
    lines.append(rule)
    return "\n".join(lines)


HELP = _help_table()


def interactive() -> None:
    offering = Offering("CS101", capacity=2, prerequisite_ids=frozenset({"MATH1"}))
    repo = InMemoryRepository(offering)
    for lid, done in [("alice", {"MATH1"}), ("bob", {"MATH1"}), ("carol", {"MATH1"}),
                      ("dave", set()), ("erin", {"MATH1"})]:
        repo.add_learner(Learner(lid, set(done)))
    service = RegistrationService(repo)
    def show_courses() -> None:
        known = sorted(offering.prerequisite_ids)
        print("Courses available:")
        print(f"  {offering.offering_id}  (requires: {', '.join(known) or 'nothing'})")
        print(f"Prerequisite courses: {', '.join(known) or '(none)'}")

    print("CS101, capacity 2, prerequisite MATH1.")
    print("Learners: alice, bob, carol, erin (have MATH1), dave (does not).")
    print(HELP)
    while True:
        try:
            line = input("> ").strip()
        except EOFError:
            break
        parts = line.split()
        if not parts:
            continue
        cmd = parts[0].lower()
        if cmd in ("quit", "exit"):
            break
        if cmd == "status" and len(parts) == 1:
            st = service.snapshot()
            print(f"Course: {st['offering_id']}  (capacity {st['capacity']}, "
                  f"seats available {st['seats_available']})")
            print(f"  Enrolled: {', '.join(st['enrolled']) or '(none)'}")
            print(f"  Waitlist: {', '.join(st['waitlist']) or '(none)'}")
        elif cmd == "add_learner" and len(parts) == 1:
            known = sorted(offering.prerequisite_ids)
            show_courses()
            try:
                lid = input("New learner name: ").strip()
                done = input("Completed prerequisites, comma separated (blank for none): ")
            except EOFError:
                break
            prereqs = {p.strip() for p in done.split(",") if p.strip()}
            unknown = sorted(prereqs - offering.prerequisite_ids)
            if not lid or " " in lid:
                print("Invalid name: must be non-empty with no spaces.")
            elif repo.get_learner(lid) is not None:
                print(f"Learner {lid!r} already exists; not changed.")
            elif unknown:
                print(f"Unknown prerequisite(s): {', '.join(unknown)}. "
                      f"Choose from: {', '.join(known)}. Learner not added.")
            else:
                repo.add_learner(Learner(lid, prereqs))
                ok = offering.prerequisite_ids <= prereqs
                print(f"Added {lid} with {sorted(prereqs) or 'no prerequisites'}.",
                      "Eligible for CS101." if ok else "Not eligible for CS101 (needs MATH1).")
        elif cmd == "update_learner" and len(parts) == 1:
            known = sorted(offering.prerequisite_ids)
            show_courses()
            try:
                lid = input("Learner name: ").strip()
                learner_obj = repo.get_learner(lid)
                if learner_obj is None:
                    print(f"Unknown learner {lid!r}. Nothing changed.")
                    continue
                print(f"Current completed prerequisites: {sorted(learner_obj.completed_prerequisite_ids) or '(none)'}")
                done = input("New completed prerequisites, comma separated (blank for none): ")
            except EOFError:
                break
            prereqs = {p.strip() for p in done.split(",") if p.strip()}
            unknown = sorted(prereqs - offering.prerequisite_ids)
            if unknown:
                print(f"Unknown prerequisite(s): {', '.join(unknown)}. "
                      f"Choose from: {', '.join(known)}. Nothing changed.")
            elif repo.is_enrolled(lid) and not offering.prerequisite_ids <= prereqs:
                print(f"{lid} is enrolled; removing required prerequisites is not allowed. "
                      "Drop them first. Nothing changed.")
            else:
                learner_obj.completed_prerequisite_ids = prereqs
                note = "Eligible for CS101." if offering.prerequisite_ids <= prereqs else "Not eligible for CS101."
                if repo.is_waitlisted(lid) and not offering.prerequisite_ids <= prereqs:
                    note += " Stays on the waitlist but will be skipped at promotion."
                print(f"Updated {lid}: {sorted(prereqs) or 'no prerequisites'}. {note}")
        elif cmd in ("enroll", "drop") and len(parts) <= 3:
            # Ask only for what was not typed. A single value equal to the
            # course id is taken as the course; any other single value as the learner.
            course = learner = ""
            if len(parts) == 3:
                course, learner = parts[1], parts[2]
            elif len(parts) == 2:
                if parts[1] == offering.offering_id:
                    course = parts[1]
                else:
                    learner = parts[1]
            try:
                if not course:
                    show_courses()
                    course = input("Course: ").strip()
                if not learner:
                    learner = input("Learner: ").strip()
            except EOFError:
                break
            if cmd == "enroll":
                r = service.enroll(course, learner)
                print(r.status.value, "-", r.message, f"[{course} / {learner}]")
            else:
                r = service.drop(course, learner)
                print(r.status.value, "-", r.message,
                      f"(promoted: {r.promoted_learner_id})" if r.promoted_learner_id else "")
        else:
            print(HELP)


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "interactive":
        interactive()
        return
    offering = Offering("CS101", capacity=2, prerequisite_ids=frozenset({"MATH1"}))
    repo = InMemoryRepository(offering)
    for lid, done in [("alice", {"MATH1"}), ("bob", {"MATH1"}), ("carol", {"MATH1"}),
                      ("dave", set()), ("erin", {"MATH1"})]:
        repo.add_learner(Learner(lid, set(done)))
    service = RegistrationService(repo)

    def show(label: str, result: object) -> None:
        print(f"{label:<22} -> {result.status.value}")  # type: ignore[attr-defined]
        print(f"{'':<22}    state: {service.snapshot()}")

    for lid in ["alice", "bob", "carol", "dave", "erin", "alice"]:
        show(f"enroll {lid}", service.enroll("CS101", lid))
    # dave is on no list (prereq failed). Make a waitlisted learner ineligible to show skip-and-retain.
    repo.get_learner("carol").completed_prerequisite_ids.clear()  # type: ignore[union-attr]
    show("drop alice", service.drop("CS101", "alice"))
    show("drop alice (again)", service.drop("CS101", "alice"))


if __name__ == "__main__":
    main()
