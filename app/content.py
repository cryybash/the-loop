"""Load course content from disk. Files are the source of truth."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"

MEDIA_EXTS = {".mp4", ".webm", ".vtt", ".jpg", ".png", ".md"}


def _media_file(cdir: Path, rel: Any) -> Path | None:
    """Resolve a media path under <course>/media. Reject absolute paths and .."""
    raw = str(rel or "").strip()
    if not raw:
        return None
    parts = Path(raw).parts
    if Path(raw).is_absolute() or ".." in parts:
        return None
    root = (cdir / "media").resolve()
    path = (root / raw).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return None
    if path.suffix.lower() not in MEDIA_EXTS:
        return None
    return path


def _media_url(cdir: Path, course_slug: str, path: Path) -> str:
    rel = path.relative_to(cdir / "media").as_posix()
    return f"/media/{course_slug}/{rel}"


def _videos(meta: dict[str, Any], cdir: Path, course_slug: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for raw in meta.get("videos") or []:
        if not isinstance(raw, dict):
            continue
        src = _media_file(cdir, raw.get("src"))
        if not src or not src.is_file():
            print(f"content: {cdir.name}: video source missing: {raw.get('src')}", file=sys.stderr)
            continue
        item: dict[str, Any] = {
            "id": str(raw.get("id") or src.stem),
            "title": str(raw.get("title") or src.stem),
            "src": _media_url(cdir, course_slug, src),
            "poster": "",
            "captions": "",
            "transcript": "",
            "duration": 0,
            "credit": str(raw.get("credit") or ""),
            "license": str(raw.get("license") or ""),
            "source_url": "",
        }
        for key in ("poster", "captions", "transcript"):
            p = _media_file(cdir, raw.get(key))
            if p and p.is_file():
                item[key] = _media_url(cdir, course_slug, p)
            elif raw.get(key):
                print(f"content: {cdir.name}: video {key} missing: {raw.get(key)}", file=sys.stderr)
        try:
            item["duration"] = max(0, int(raw.get("duration") or 0))
        except (TypeError, ValueError):
            item["duration"] = 0
        source_url = str(raw.get("source_url") or "").strip()
        if source_url.startswith("https://"):
            item["source_url"] = source_url
        out.append(item)
    return out


def _split_front(text: str) -> tuple[dict[str, Any], str]:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            meta = yaml.safe_load(parts[1]) or {}
            return meta, parts[2].lstrip("\n")
    return {}, text


def _draft_body(sess: dict[str, Any]) -> str:
    """A syllabus-only body for sessions declared in course.yaml without prose."""
    build = str(sess.get("build") or "").strip()
    objective = str(sess.get("objective") or "").strip()
    lines = ["## Build", "", build or objective or "Details land when you reach this session."]
    extra = str(sess.get("notes") or "").strip()
    if extra:
        lines += ["", "## Notes", "", extra]
    return "\n".join(lines)


def _normalise(
    meta: dict[str, Any],
    slug: str,
    body: str,
    week: dict[str, Any],
    cdir: Path | None = None,
    course_slug: str = "",
) -> dict[str, Any]:
    return {
        "slug": slug,
        "title": meta.get("title", slug),
        "day": meta.get("day"),
        "order": meta.get("order"),
        "minutes": meta.get("minutes", 75),
        "type": meta.get("type", "build"),
        "objective": meta.get("objective", ""),
        "cold_open": meta.get("cold_open"),
        "done_when": meta.get("done_when", []) or [],
        "sources": meta.get("sources", []) or [],
        "videos": _videos(meta, cdir, course_slug) if cdir else [],
        "build": meta.get("build", ""),
        "draft": bool(meta.get("draft")),
        "body": body,
        "week": week["slug"],
        "week_title": week["title"],
    }


def _sort_key(sess: dict[str, Any]) -> tuple:
    day = sess.get("day")
    order = sess.get("order")
    return (
        day if isinstance(day, int) else 10_000,
        order if isinstance(order, int) else 10_000,
        str(sess.get("slug", "")),
    )


def load_courses() -> list[dict[str, Any]]:
    courses: list[dict[str, Any]] = []
    if not CONTENT_DIR.exists():
        return courses

    for cdir in sorted(p for p in CONTENT_DIR.iterdir() if p.is_dir()):
        cfg_file = cdir / "course.yaml"
        if not cfg_file.exists():
            continue
        try:
            cfg = yaml.safe_load(cfg_file.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            # A typo in one course must not take down the whole site. Surface it
            # in the server log and keep every other course usable.
            print(f"content: skipping {cfg_file}: {exc}", file=sys.stderr)
            continue
        course_slug = str(cfg.get("slug", cdir.name))
        weeks: list[dict[str, Any]] = []
        for w in cfg.get("weeks", []) or []:
            week = {
                "slug": str(w.get("slug", "")),
                "title": w.get("title", w.get("slug", "")),
                "subtitle": w.get("subtitle", ""),
                "outcome": w.get("outcome", ""),
                "order": w.get("order"),
            }
            wdir = cdir / week["slug"]
            sessions: dict[str, dict[str, Any]] = {}

            # YAML-only sessions first; a markdown file with the same slug overrides.
            for raw in w.get("sessions", []) or []:
                slug = str(raw.get("slug", "")).strip()
                if not slug:
                    continue
                meta = dict(raw)
                meta.setdefault("draft", True)
                sessions[slug] = _normalise(
                    meta, slug, _draft_body(meta), week, cdir, course_slug
                )

            if wdir.exists():
                for f in sorted(wdir.glob("*.md")):
                    try:
                        meta, body = _split_front(f.read_text(encoding="utf-8"))
                    except yaml.YAMLError as exc:
                        print(f"content: skipping {f}: {exc}", file=sys.stderr)
                        continue
                    meta.setdefault("draft", False)
                    sessions[f.stem] = _normalise(
                        meta, f.stem, body, week, cdir, course_slug
                    )

            weeks.append({**week, "sessions": sorted(sessions.values(), key=_sort_key)})

        weeks.sort(key=lambda w: w["order"] if isinstance(w["order"], int) else 10_000)
        courses.append(
            {
                "slug": course_slug,
                "dir": cdir.name,
                "title": cfg.get("title", cdir.name),
                "tagline": cfg.get("tagline", ""),
                "description": cfg.get("description", ""),
                "accent": cfg.get("accent", "#ffc45c"),
                "language": cfg.get("language", ""),
                "status": cfg.get("status", "active"),
                "group": cfg.get("group", "Core"),
                "order": cfg.get("order", 10_000),
                "focus": cfg.get("focus", []),
                "track": str(cfg.get("track") or ""),
                "variant": str(cfg.get("variant") or ""),
                "level": str(cfg.get("level") or ""),
                "prerequisites": [
                    str(p) for p in (cfg.get("prerequisites") or []) if str(p).strip()
                ],
                "hours": cfg.get("hours"),
                "outcome": str(cfg.get("outcome") or ""),
                "capstone": str(cfg.get("capstone") or ""),
                "weeks": weeks,
            }
        )
    courses.sort(key=lambda c: (c["order"], c["title"]))
    return courses


def find_course(slug: str) -> dict[str, Any] | None:
    for c in load_courses():
        if c["slug"] == slug:
            return c
    return None


def flat_sessions(course: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for w in course["weeks"]:
        for s in w["sessions"]:
            out.append({**s, "week": w["slug"], "week_title": w["title"]})
    return out


def find_session(course: dict[str, Any], slug: str) -> dict[str, Any] | None:
    for s in flat_sessions(course):
        if s["slug"] == slug:
            return s
    return None


def _json(course_dir: str, name: str, default):
    p = CONTENT_DIR / course_dir / name
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def drills(course_slug: str) -> dict[str, list[dict[str, Any]]]:
    data = _json(course_slug, "drills.json", {})
    return {str(k): v for k, v in data.items()}


def deck(course_slug: str) -> list[dict[str, Any]]:
    data = _json(course_slug, "deck.json", [])
    return data if isinstance(data, list) else []


def roadmap_seed() -> list[dict[str, Any]]:
    p = CONTENT_DIR / "roadmaps" / "seed.yaml"
    if not p.exists():
        return []
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return []
    return data if isinstance(data, list) else []


def tracks() -> list[dict[str, Any]]:
    """The track registry, with one quick and one deep course per entry."""
    p = CONTENT_DIR / "tracks.yaml"
    if not p.exists():
        return []
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError:
        return []
    raw = data.get("tracks") if isinstance(data, dict) else data
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        out.append(
            {
                "slug": str(item.get("slug") or ""),
                "title": str(item.get("title") or ""),
                "school": str(item.get("school") or ""),
                "quick": str(item.get("quick") or ""),
                "deep": str(item.get("deep") or ""),
                "missing": item.get("missing") if isinstance(item.get("missing"), dict) else {},
            }
        )
    return out
