"""Load interactive coding problems from content/<course>/problems/*.yaml."""

from __future__ import annotations

import sys
from typing import Any

import yaml

from .content import CONTENT_DIR


def _clean_case(raw: Any, mode: str) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    name = str(raw.get("name") or "").strip()
    if not name:
        return None
    case: dict[str, Any] = {"name": name, "hidden": bool(raw.get("hidden"))}
    if mode == "stdio":
        case["stdin"] = str(raw.get("stdin") or "")
        case["expected_stdout"] = str(raw.get("expected_stdout") or "")
    else:
        case["args"] = list(raw.get("args") or [])
        case["expected"] = raw.get("expected")
    return case


def _clean(raw: Any, fallback_course: str) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    pid = str(raw.get("id") or "").strip()
    if not pid or not raw.get("prompt"):
        return None
    mode = str(raw.get("mode") or "function")
    if mode not in {"function", "stdio"}:
        mode = "function"
    function = str(raw.get("function") or "").strip()
    if mode == "function" and not function:
        return None
    cases = [c for c in (_clean_case(x, mode) for x in raw.get("cases") or []) if c]
    if not cases:
        return None
    limits = raw.get("limits") or {}
    try:
        seconds = max(1, int(limits.get("seconds") or 2))
        memory_mb = max(32, int(limits.get("memory_mb") or 256))
    except (TypeError, ValueError):
        seconds, memory_mb = 2, 256
    hints = raw.get("hints") or []
    return {
        "id": pid,
        "course": str(raw.get("course") or fallback_course),
        "session": str(raw.get("session") or ""),
        "title": str(raw.get("title") or pid),
        "difficulty": str(raw.get("difficulty") or "easy"),
        "tags": [str(t) for t in raw.get("tags") or []],
        "mode": mode,
        "function": function,
        "prompt": str(raw.get("prompt") or ""),
        "starter": str(raw.get("starter") or ""),
        "cases": cases,
        "limits": {"seconds": seconds, "memory_mb": memory_mb},
        "hints": [str(h) for h in hints],
        "solution": str(raw.get("solution") or ""),
    }


def load_all() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not CONTENT_DIR.exists():
        return out
    for cdir in sorted(p for p in CONTENT_DIR.iterdir() if p.is_dir()):
        pdir = cdir / "problems"
        if not pdir.exists():
            continue
        for f in sorted(pdir.glob("*.yaml")):
            try:
                raw = yaml.safe_load(f.read_text(encoding="utf-8"))
            except yaml.YAMLError as exc:
                print(f"problems: skipping {f}: {exc}", file=sys.stderr)
                continue
            problem = _clean(raw, cdir.name)
            if not problem:
                print(f"problems: skipping malformed {f}", file=sys.stderr)
                continue
            out.append(problem)
    return out


def find(pid: str) -> dict[str, Any] | None:
    return next((p for p in load_all() if p["id"] == pid), None)


def public_case(case: dict[str, Any]) -> dict[str, Any]:
    if "stdin" in case:
        return {
            "name": case["name"],
            "stdin": case["stdin"],
            "expected_stdout": case["expected_stdout"],
        }
    return {"name": case["name"], "args": case["args"], "expected": case["expected"]}


def public(
    problem: dict[str, Any], solved: bool = False, include_hints: bool = True
) -> dict[str, Any]:
    out = {
        "id": problem["id"],
        "course": problem["course"],
        "session": problem["session"],
        "title": problem["title"],
        "difficulty": problem["difficulty"],
        "tags": problem["tags"],
        "mode": problem["mode"],
        "function": problem["function"],
        "prompt": problem["prompt"],
        "starter": problem["starter"],
        "limits": problem["limits"],
        "cases": [public_case(c) for c in problem["cases"] if not c["hidden"]],
        "hidden_count": sum(1 for c in problem["cases"] if c["hidden"]),
        "solved": solved,
    }
    if include_hints:
        out["hints"] = problem["hints"]
    return out


def summary(problem: dict[str, Any], solved: bool = False) -> dict[str, Any]:
    return {
        "id": problem["id"],
        "course": problem["course"],
        "session": problem["session"],
        "title": problem["title"],
        "difficulty": problem["difficulty"],
        "tags": problem["tags"],
        "hidden_count": sum(1 for c in problem["cases"] if c["hidden"]),
        "solved": solved,
    }
