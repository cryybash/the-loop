#!/usr/bin/env python3
"""Offline checks for assessments, problems, and their public payloads.

    uv run python tools/qa_learning.py

No server and no network. The judge is exercised in its real sandbox for each
problem's reference solution.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import assessments, content, judge, problems, render  # noqa: E402

FORBIDDEN = {"answer", "explanation", "aliases", "solution", "hidden"}


def walk_keys(value, out: set[str]) -> None:
    if isinstance(value, dict):
        out.update(value.keys())
        for item in value.values():
            walk_keys(item, out)
    elif isinstance(value, list):
        for item in value:
            walk_keys(item, out)


def main() -> int:
    failures: list[str] = []
    courses = content.load_courses()
    assessment_count = check_count = question_count = 0

    for course in courses:
        data = assessments.load(course["slug"], course.get("dir"))
        weeks = {w["slug"] for w in course["weeks"]}
        sessions = {
            s["slug"] for w in course["weeks"] for s in w["sessions"]
        }
        bodies = {
            s["slug"]: s.get("body", "") for w in course["weeks"] for s in w["sessions"]
        }
        for a in data["checks"] + data["tests"] + ([data["exam"]] if data.get("exam") else []):
            assessment_count += 1
            if a["kind"] == "check":
                check_count += 1
                if a["session"] and a["session"] not in sessions:
                    failures.append(f"{a['id']}: unknown session {a['session']}")
                if a["after"]:
                    slugs = {h["slug"] for h in render.toc(bodies.get(a["session"], ""))}
                    if a["after"] not in slugs:
                        failures.append(
                            f"{a['id']}: after={a['after']} is not a heading in {a['session']}"
                        )
            for q in a["questions"]:
                question_count += 1
                if not q["explanation"]:
                    failures.append(f"{a['id']}/{q['id']}: no explanation")
                if q["type"] == "short" and not q["answer"]:
                    failures.append(f"{a['id']}/{q['id']}: no accepted answer")
            public = assessments.public(a)
            keys: set[str] = set()
            walk_keys(public, keys)
            leaked = FORBIDDEN & keys
            if leaked:
                failures.append(f"{a['id']}: public payload leaks {sorted(leaked)}")

        for t in data["tests"]:
            unknown = [w for w in t["weeks"] if w not in weeks]
            if unknown:
                failures.append(f"{t['id']}: unknown weeks {unknown}")
            scope = assessments.scope(t, course)
            represented = {q["session"] for q in t["questions"] if q.get("session")}
            missing = [s for s in scope if s not in represented]
            if missing:
                failures.append(f"{t['id']}: blueprint misses {missing}")
        if data.get("exam"):
            represented = {q["session"] for q in data["exam"]["questions"] if q.get("session")}
            missing = [s for s in sessions if s not in represented]
            if missing:
                failures.append(f"{data['exam']['id']}: blueprint misses {missing}")

    # Locking logic, simulated with plain data (no database).
    demo = next((c for c in courses if c["slug"] == "python-reboot"), courses[0])
    demo_data = assessments.load(demo["slug"], demo.get("dir"))
    if demo_data["tests"]:
        first = demo_data["tests"][0]
        scope = set(assessments.scope(first, demo))
        locked = assessments.summaries(demo_data, demo, set(), [])
        row = next(r for r in locked if r["id"] == first["id"])
        if row["state"] != "locked":
            failures.append("lock simulation: test should start locked")
        ready = assessments.summaries(demo_data, demo, scope, [])
        row = next(r for r in ready if r["id"] == first["id"])
        if row["state"] != "ready":
            failures.append("lock simulation: test should unlock when its week is done")
        if demo_data.get("exam"):
            all_sessions = set(assessments.scope(demo_data["exam"], demo))
            rows = [
                {"assessment": t["id"], "score": 1, "max_score": 1,
                 "passed": 1, "finished_at": "2026-01-01T00:00:00+00:00"}
                for t in demo_data["tests"]
            ]
            open_exam = assessments.summaries(demo_data, demo, all_sessions, rows)
            exam = next(r for r in open_exam if r["kind"] == "exam")
            if exam["state"] != "ready":
                failures.append("lock simulation: exam should unlock after tests pass")
            no_tests = assessments.summaries(demo_data, demo, all_sessions, [])
            exam = next(r for r in no_tests if r["kind"] == "exam")
            if exam["state"] != "locked":
                failures.append("lock simulation: exam should stay locked without tests")

    # Problems: shape, hidden split, public payload, reference solution.
    problem_list = problems.load_all()
    if len(problem_list) < 8:
        failures.append(f"expected at least 8 problems, found {len(problem_list)}")
    sandbox = judge.available()
    for p in problem_list:
        visible = [c for c in p["cases"] if not c["hidden"]]
        hidden = [c for c in p["cases"] if c["hidden"]]
        if len(visible) < 2:
            failures.append(f"{p['id']}: fewer than 2 visible cases")
        if len(hidden) < 2:
            failures.append(f"{p['id']}: fewer than 2 hidden cases")
        if not p["solution"]:
            failures.append(f"{p['id']}: no solution")
            continue
        public = problems.public(p)
        keys = set()
        walk_keys(public, keys)
        leaked = {"solution"} & keys
        if leaked:
            failures.append(f"{p['id']}: public payload leaks {sorted(leaked)}")
        if sandbox["available"]:
            result = judge.run(p, p["solution"], p["cases"])
            if not result["passed"]:
                failures.append(
                    f"{p['id']}: solution failed ({result['status']}: {result.get('error', '')})"
                )

    print(
        f"{len(courses)} courses · {assessment_count} assessments "
        f"({check_count} checks) · {question_count} questions · "
        f"{len(problem_list)} problems"
    )
    print(f"judge: {sandbox['mode'] or 'unavailable'} — {sandbox['detail']}")
    if failures:
        print(f"\n{len(failures)} problem(s):")
        for failure in failures:
            print("  -", failure)
        return 1
    print("Learning QA passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
