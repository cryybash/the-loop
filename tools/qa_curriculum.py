#!/usr/bin/env python3
"""Curriculum QA: the two-tier course model, tracks, and roadmaps.

    uv run python tools/qa_curriculum.py

Offline. No server and no network. `tools/check_sources.py` is the separate
link-rot gate; this tool checks structure, honest counts, and public payloads.

Courses with `status: active` are treated as shipped: they must meet the
variant contract. `next` and `later` courses are planned work, so the same
gaps are warnings instead of failures. A course cannot quietly claim `active`
and skip its tests, capstone, or sources.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import assessments, content, problems  # noqa: E402

VARIANTS = {"quick", "deep"}
LEVELS = {"foundation", "intermediate", "advanced"}
SCHOOLS = {"Foundations", "Software and systems", "Linux and operations", "Security", "Embedded"}
QUICK_RANGE = (8, 12)
DEEP_RANGE = (24, 40)
SHIPPED = "active"
FORBIDDEN = {"answer", "explanation", "aliases", "solution", "hidden"}


def load_tracks() -> list[dict[str, Any]]:
    path = content.CONTENT_DIR / "tracks.yaml"
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    tracks = data.get("tracks") if isinstance(data, dict) else data
    return tracks if isinstance(tracks, list) else []


def walk_keys(value: Any, out: set[str]) -> None:
    if isinstance(value, dict):
        out.update(value.keys())
        for item in value.values():
            walk_keys(item, out)
    elif isinstance(value, list):
        for item in value:
            walk_keys(item, out)


def main() -> int:
    failures: list[str] = []
    warnings: list[str] = []

    courses = content.load_courses()
    by_slug = {c["slug"]: c for c in courses}
    tracks = load_tracks()
    if not tracks:
        failures.append("content/tracks.yaml is missing or empty")
    track_by_slug = {str(t.get("slug")): t for t in tracks if isinstance(t, dict)}

    def fail(msg: str) -> None:
        failures.append(msg)

    def warn(msg: str) -> None:
        warnings.append(msg)

    def shipped(course: dict[str, Any]) -> bool:
        return str(course.get("status") or "") == SHIPPED

    # ---------------------------------------------------------- course fields
    for course in courses:
        slug = course["slug"]
        for field in ("track", "variant", "level", "outcome"):
            if not str(course.get(field) or "").strip():
                fail(f"{slug}: missing course field `{field}`")
        variant = course.get("variant")
        if variant and variant not in VARIANTS:
            fail(f"{slug}: variant={variant!r} is not quick or deep")
        if course.get("level") and course["level"] not in LEVELS:
            fail(f"{slug}: level={course['level']!r} is not a known level")
        hours = course.get("hours")
        if not isinstance(hours, int) or hours <= 0:
            fail(f"{slug}: hours must be a positive integer")
        if course.get("track") and course["track"] not in track_by_slug:
            fail(f"{slug}: track={course['track']!r} is not declared in tracks.yaml")
        for prereq in course.get("prerequisites", []):
            if prereq not in by_slug:
                msg = f"{slug}: prerequisite {prereq!r} is not a course"
                (fail if shipped(course) else warn)(msg)

        flat = content.flat_sessions(course)
        lo, hi = QUICK_RANGE if variant == "quick" else DEEP_RANGE
        if not lo <= len(flat) <= hi:
            msg = f"{slug}: {len(flat)} sessions; {variant} target is {lo}-{hi}"
            (fail if shipped(course) else warn)(msg)

        # ------------------------------------------------------ session contract
        for sess in flat:
            where = f"{slug}/{sess['slug']}"
            if not str(sess.get("objective") or "").strip():
                fail(f"{where}: no objective")
            body = str(sess.get("body") or "")
            if not str(sess.get("build") or "").strip() and "## Build" not in body:
                fail(f"{where}: no build task")
            if len(sess.get("done_when") or []) < 2:
                fail(f"{where}: fewer than two done-when criteria")
            sources = sess.get("sources") or []
            if len(sources) < 2:
                fail(f"{where}: {len(sources)} source(s); two required")
            has_primary = any(
                str(s.get("kind") or "") == "primary" for s in sources if isinstance(s, dict)
            )
            if not has_primary:
                warn(f"{where}: no primary source")
            for source in sources:
                if not isinstance(source, dict) or not str(source.get("url") or "").startswith(
                    ("http://", "https://")
                ):
                    fail(f"{where}: malformed source {source!r}")

        # -------------------------------------------------------- assessments
        data = assessments.load(slug, course.get("dir"))
        if shipped(course) and variant == "quick" and not data.get("exam"):
            fail(f"{slug}: shipped quick course has no final assessment")
        if variant == "deep":
            if shipped(course):
                if len(data["tests"]) < 2:
                    fail(f"{slug}: shipped deep course needs at least two module tests")
                if not data.get("exam"):
                    fail(f"{slug}: shipped deep course has no final exam")
                capstone = str(course.get("capstone") or "").strip()
                if not capstone:
                    fail(f"{slug}: shipped deep course declares no `capstone:` session")
                elif capstone not in {s["slug"] for s in flat}:
                    fail(f"{slug}: capstone={capstone!r} is not a session")
            elif len(data["tests"]) < 2:
                warn(f"{slug}: deep course has {len(data['tests'])} module test(s) so far")

        for a in data["checks"] + data["tests"] + ([data["exam"]] if data.get("exam") else []):
            keys: set[str] = set()
            walk_keys(assessments.public(a), keys)
            leaked = FORBIDDEN & keys
            if leaked:
                fail(f"{a['id']}: public payload leaks {sorted(leaked)}")

    # ----------------------------------------------------------- track model
    seen_quick: dict[str, str] = {}
    seen_deep: dict[str, str] = {}
    for slug, track in track_by_slug.items():
        title = track.get("title", slug)
        if not title:
            fail(f"track {slug}: no title")
        if track.get("school") and track["school"] not in SCHOOLS:
            fail(f"track {slug}: unknown school {track['school']!r}")
        missing = track.get("missing") or {}
        if not isinstance(missing, dict):
            fail(f"track {slug}: `missing` must be a mapping of variant -> reason")
            missing = {}
        for variant, key in (("quick", "quick"), ("deep", "deep")):
            target = str(track.get(key) or "").strip()
            if not target:
                fail(f"track {slug}: no {variant} course slug")
                continue
            reason = str(missing.get(variant) or "").strip()
            course = by_slug.get(target)
            if course is None:
                if not reason:
                    fail(
                        f"track {slug}: {variant} course {target!r} "
                        "does not exist and has no reason"
                    )
                continue
            if course.get("track") != slug:
                fail(f"track {slug}: {target!r} declares track={course.get('track')!r}")
            if course.get("variant") != variant:
                fail(f"track {slug}: {target!r} declares variant={course.get('variant')!r}")
            if variant == "quick":
                seen_quick.setdefault(slug, target)
            else:
                seen_deep.setdefault(slug, target)
        if slug in seen_quick and slug in seen_deep and seen_quick[slug] == seen_deep[slug]:
            fail(f"track {slug}: quick and deep point at the same course")

    # ------------------------------------------------------------- roadmaps
    roadmap_slugs: set[str] = set()
    roadmap_nodes = 0
    for rm in content.roadmap_seed():
        if not isinstance(rm, dict):
            fail(f"roadmap: malformed entry {rm!r}")
            continue
        rslug = str(rm.get("slug") or "").strip()
        if not rslug:
            fail("roadmap: missing slug")
        elif rslug in roadmap_slugs:
            fail(f"roadmap {rslug}: duplicate slug")
        roadmap_slugs.add(rslug)
        for m in rm.get("milestones") or []:
            if not str(m.get("title") or "").strip():
                fail(f"roadmap {rslug}: milestone without a title")
            for n in m.get("nodes") or []:
                roadmap_nodes += 1
                node = str(n.get("title") or "").strip()
                course_slug = str(n.get("course") or "").strip()
                session_slug = str(n.get("session") or "").strip()
                url = str(n.get("url") or "").strip()
                note = str(n.get("note") or "").strip()
                label = f"roadmap {rslug}/{node or 'untitled'}"
                if course_slug:
                    course = by_slug.get(course_slug)
                    if course is None:
                        fail(f"{label}: unknown course {course_slug!r}")
                    elif session_slug and content.find_session(course, session_slug) is None:
                        fail(f"{label}: unknown session {course_slug}/{session_slug}")
                elif url:
                    if not url.startswith(("http://", "https://")):
                        fail(f"{label}: url must be http(s)")
                elif not note:
                    fail(f"{label}: needs a course, an external url, or a note")

    # -------------------------------------------------------------- duplicates
    for label, values in (
        ("course slug", [c["slug"] for c in courses]),
        ("assessment id", [a["id"] for c in courses for a in _all_assessments(c)]),
        ("problem id", [p["id"] for p in problems.load_all()]),
    ):
        seen: set[str] = set()
        for value in values:
            if value in seen:
                fail(f"duplicate {label}: {value}")
            seen.add(value)
    for course in courses:
        slugs = [s["slug"] for s in content.flat_sessions(course)]
        if len(slugs) != len(set(slugs)):
            fail(f"{course['slug']}: duplicate session slug")

    # ------------------------------------------------------------------ report
    quick = sum(1 for c in courses if c.get("variant") == "quick")
    deep = sum(1 for c in courses if c.get("variant") == "deep")
    sessions = sum(len(content.flat_sessions(c)) for c in courses)
    print(
        f"qa_curriculum: {len(courses)} courses ({quick} quick, {deep} deep), "
        f"{sessions} sessions, {len(tracks)} tracks, {len(roadmap_slugs)} roadmaps, "
        f"{roadmap_nodes} roadmap nodes"
    )
    for msg in warnings:
        print(f"  warn: {msg}")
    for msg in failures:
        print(f"  FAIL: {msg}")
    if failures:
        print(f"\nqa_curriculum: {len(failures)} failure(s), {len(warnings)} warning(s)")
        return 1
    print(f"qa_curriculum: OK ({len(warnings)} warning(s))")
    print("  manual: sample each new course against its provider scope for copied prose")
    return 0


def _all_assessments(course: dict[str, Any]) -> list[dict[str, Any]]:
    data = assessments.load(course["slug"], course.get("dir"))
    out = list(data["checks"]) + list(data["tests"])
    if data.get("exam"):
        out.append(data["exam"])
    return out


if __name__ == "__main__":
    raise SystemExit(main())
