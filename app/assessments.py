"""Assessments: section checks, module tests, and the final exam.

The answer key lives only in this process. Public payloads are built by
``public_*`` and never include ``answer``, ``aliases`` or ``explanation``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .content import CONTENT_DIR

KINDS = {"check", "test", "exam"}
DEFAULT_PASS = 0.8


def _course_dir(course_slug: str, course_dir: str | None = None) -> Path:
    return CONTENT_DIR / (course_dir or course_slug)


def load(course_slug: str, course_dir: str | None = None) -> dict[str, Any]:
    path = _course_dir(course_slug, course_dir) / "assessments.json"
    empty: dict[str, Any] = {"checks": [], "tests": [], "exam": None}
    if not path.exists():
        return empty
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"assessments: skipping {path}: {exc}", file=sys.stderr)
        return empty
    if not isinstance(raw, dict):
        return empty

    checks: list[dict[str, Any]] = []
    for item in raw.get("checks") or []:
        clean = _clean_assessment(item, "check")
        if clean and clean.get("session"):
            checks.append(clean)

    tests: list[dict[str, Any]] = []
    for item in raw.get("tests") or []:
        clean = _clean_assessment(item, "test")
        if clean:
            tests.append(clean)

    exam = _clean_assessment(raw.get("exam"), "exam") if raw.get("exam") else None
    return {"checks": checks, "tests": tests, "exam": exam}


def _clean_assessment(item: Any, kind: str) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    aid = str(item.get("id") or "").strip()
    if not aid:
        return None
    questions = []
    for q in item.get("questions") or []:
        clean = _clean_question(q)
        if clean:
            questions.append(clean)
    if not questions:
        return None
    if kind == "check":
        minutes, attempts = 0, 0
    elif kind == "test":
        minutes = int(item.get("minutes") or 20)
        attempts = int(item.get("attempts") or 3)
    else:
        minutes = int(item.get("minutes") or 60)
        attempts = int(item.get("attempts") or 2)
    try:
        pass_mark = float(item.get("pass") or DEFAULT_PASS)
    except (TypeError, ValueError):
        pass_mark = DEFAULT_PASS
    weeks = item.get("weeks") or []
    return {
        "id": aid,
        "kind": kind,
        "title": str(item.get("title") or aid),
        "session": str(item.get("session") or ""),
        "after": str(item.get("after") or ""),
        "weeks": [str(w) for w in weeks] if isinstance(weeks, list) else [],
        "pass": min(1.0, max(0.0, pass_mark)),
        "minutes": max(0, minutes),
        "attempts": max(0, attempts),
        "questions": questions,
    }


def _clean_question(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    qid = str(item.get("id") or "").strip()
    qtype = str(item.get("type") or "single").strip()
    if not qid or qtype not in {"single", "multi", "truefalse", "short", "predict"}:
        return None
    prompt = str(item.get("prompt") or "").strip()
    if not prompt:
        return None
    options = item.get("options")
    options = [str(o) for o in options] if isinstance(options, list) else []
    answer = item.get("answer")
    if qtype in {"single", "predict"} and not isinstance(answer, int):
        try:
            answer = int(answer)
        except (TypeError, ValueError):
            return None
        if not 0 <= answer < len(options):
            return None
    if qtype == "multi":
        if not isinstance(answer, list):
            return None
        try:
            answer = sorted({int(a) for a in answer})
        except (TypeError, ValueError):
            return None
        if any(not 0 <= a < len(options) for a in answer):
            return None
    if qtype == "truefalse" and not isinstance(answer, bool):
        return None
    aliases = item.get("aliases")
    aliases = [str(a) for a in aliases] if isinstance(aliases, list) else []
    if qtype == "short":
        base = answer if isinstance(answer, list) else [answer]
        accepted = [str(a) for a in base if a is not None] + aliases
        if not accepted:
            return None
        answer = accepted
    try:
        points = float(item.get("points") or 1)
    except (TypeError, ValueError):
        points = 1.0
    return {
        "id": qid,
        "type": qtype,
        "session": str(item.get("session") or ""),
        "prompt": prompt,
        "options": options,
        "answer": answer,
        "explanation": str(item.get("explanation") or "").strip(),
        "points": max(0.0, points),
    }


def find(data: dict[str, Any], aid: str) -> dict[str, Any] | None:
    for a in data["checks"]:
        if a["id"] == aid:
            return a
    for a in data["tests"]:
        if a["id"] == aid:
            return a
    exam = data.get("exam")
    if exam and exam["id"] == aid:
        return exam
    return None


def checks_for(data: dict[str, Any], session_slug: str) -> list[dict[str, Any]]:
    return [c for c in data["checks"] if c["session"] == session_slug]


def public_question(q: dict[str, Any]) -> dict[str, Any]:
    out = {
        "id": q["id"],
        "type": q["type"],
        "prompt": q["prompt"],
        "points": q["points"],
    }
    if q["options"]:
        out["options"] = q["options"]
    return out


def public(a: dict[str, Any], with_questions: bool = True) -> dict[str, Any]:
    out = {
        "id": a["id"],
        "kind": a["kind"],
        "title": a["title"],
        "pass": a["pass"],
        "minutes": a["minutes"],
        "attempts": a["attempts"],
        "question_count": len(a["questions"]),
        "weeks": a["weeks"],
    }
    if a["kind"] == "check":
        out["session"] = a["session"]
        out["after"] = a["after"]
    if with_questions:
        out["questions"] = [public_question(q) for q in a["questions"]]
    return out


def max_score(a: dict[str, Any]) -> float:
    return sum(q["points"] for q in a["questions"])


def _norm_text(value: Any) -> str:
    return " ".join(str(value if value is not None else "").strip().lower().split())


def _as_list(value: Any) -> list[int] | None:
    if not isinstance(value, list):
        return None
    try:
        return sorted({int(v) for v in value})
    except (TypeError, ValueError):
        return None


def grade(a: dict[str, Any], answers: dict[str, Any]) -> list[dict[str, Any]]:
    results = []
    for q in a["questions"]:
        given = answers.get(q["id"])
        correct = False
        if q["type"] in {"single", "predict"}:
            try:
                correct = int(given) == q["answer"]
            except (TypeError, ValueError):
                correct = False
        elif q["type"] == "multi":
            got = _as_list(given)
            correct = got is not None and got == q["answer"]
        elif q["type"] == "truefalse":
            if isinstance(given, bool):
                correct = given == q["answer"]
            elif isinstance(given, str) and given.lower() in {"true", "false"}:
                correct = (given.lower() == "true") == q["answer"]
        elif q["type"] == "short":
            text = _norm_text(given)
            correct = bool(text) and any(text == _norm_text(a_) for a_ in q["answer"])
        results.append(
            {
                "id": q["id"],
                "correct": correct,
                "points": q["points"] if correct else 0,
                "max_points": q["points"],
                "answer": q["answer"],
                "explanation": q["explanation"],
            }
        )
    return results


def score(results: list[dict[str, Any]]) -> tuple[float, float]:
    return (
        sum(r["points"] for r in results),
        sum(r["max_points"] for r in results),
    )


def scope(a: dict[str, Any], course: dict[str, Any]) -> list[str]:
    if a["kind"] == "test" and a["weeks"]:
        weeks = set(a["weeks"])
        return [
            s["slug"]
            for w in course["weeks"]
            if w["slug"] in weeks
            for s in w["sessions"]
        ]
    return [s["slug"] for w in course["weeks"] for s in w["sessions"]]


def summaries(
    data: dict[str, Any],
    course: dict[str, Any],
    done: set[str],
    attempts: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Locked / ready / passed cards for a course page."""
    by_id: dict[str, list[dict[str, Any]]] = {}
    for row in attempts:
        by_id.setdefault(str(row.get("assessment")), []).append(row)

    tests_passed: set[str] = set()
    out = []
    for a in data["tests"]:
        rows = by_id.get(a["id"], [])
        if any(r.get("passed") for r in rows):
            tests_passed.add(a["id"])

    all_sessions = scope(data["exam"], course) if data.get("exam") else []
    all_done = bool(all_sessions) and all(s in done for s in all_sessions)

    def build(a: dict[str, Any]) -> dict[str, Any]:
        rows = by_id.get(a["id"], [])
        used = len(rows)
        passed = any(r.get("passed") for r in rows)
        finished = [r for r in rows if r.get("finished_at")]
        best = max(
            (round((r["score"] / r["max_score"]) * 100) for r in finished if r["max_score"]),
            default=None,
        )
        needed = [s for s in scope(a, course) if s not in done]
        if a["kind"] == "test":
            unlocked = not needed
            suffix = "s" if len(needed) != 1 else ""
            reason = (
                ""
                if unlocked
                else f"Finish {len(needed)} session{suffix} in this module."
            )
        else:
            tests_ready = all(t["id"] in tests_passed for t in data["tests"])
            unlocked = all_done and tests_ready
            if not all_sessions:
                reason = "No sessions in this course yet."
            elif needed:
                reason = f"Finish all sessions first ({len(needed)} left)."
            elif not tests_ready:
                reason = "Pass every module test first."
            else:
                reason = ""
        if passed:
            state = "passed"
        elif unlocked and used < a["attempts"]:
            state = "ready"
        elif unlocked:
            state = "exhausted"
            reason = "Attempt limit reached."
        else:
            state = "locked"
        return {
            "id": a["id"],
            "kind": a["kind"],
            "title": a["title"],
            "pass": a["pass"],
            "minutes": a["minutes"],
            "attempts": a["attempts"],
            "attempts_used": used,
            "weeks": a["weeks"],
            "question_count": len(a["questions"]),
            "unlocked": unlocked,
            "locked": state == "locked",
            "state": state,
            "reason": reason,
            "best": best,
            "passed": passed,
        }

    out.extend(build(t) for t in data["tests"])
    if data.get("exam"):
        out.append(build(data["exam"]))
    return out
