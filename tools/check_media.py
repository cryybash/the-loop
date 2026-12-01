#!/usr/bin/env python3
"""Check local lesson media without touching the network.

    uv run python tools/check_media.py

Verifies every video declared in session frontmatter has a readable file, a
poster, captions, a transcript, a duration that matches ffprobe, no identifying
metadata, and a size inside the local budget.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import content  # noqa: E402

BAD_TAGS = {"location", "author", "artist", "comment", "copyright", "description"}
MAX_BYTES = 60 * 1024 * 1024


def probe(path: Path) -> dict:
    try:
        raw = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration:format_tags",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"error": str(exc)}
    if raw.returncode != 0:
        return {"error": raw.stderr.decode("utf-8", "replace").strip()[:200]}
    try:
        data = json.loads(raw.stdout.decode() or "{}")
    except json.JSONDecodeError:
        return {"error": "ffprobe returned invalid JSON"}
    fmt = data.get("format") or {}
    return {
        "duration": float(fmt.get("duration") or 0),
        "tags": {str(k).lower(): str(v) for k, v in (fmt.get("tags") or {}).items()},
    }


def media_path(course: dict, url: str) -> Path:
    name = url.rsplit("/", 1)[-1]
    return content.CONTENT_DIR / course.get("dir", course["slug"]) / "media" / name


def main() -> int:
    failures: list[str] = []
    total = 0
    for course in content.load_courses():
        for week in course["weeks"]:
            for session in week["sessions"]:
                for video in session.get("videos") or []:
                    total += 1
                    label = f"{course['slug']}/{session['slug']}:{video['id']}"
                    src = media_path(course, video["src"])
                    if not src.is_file():
                        failures.append(f"{label}: source missing")
                        continue
                    if src.stat().st_size > MAX_BYTES:
                        failures.append(f"{label}: over 60 MB")
                    info = probe(src)
                    if info.get("error"):
                        failures.append(f"{label}: ffprobe: {info['error']}")
                    else:
                        if video.get("duration") and abs(info["duration"] - video["duration"]) > 2:
                            failures.append(
                                f"{label}: duration says {video['duration']}s, "
                                f"file is {info['duration']:.1f}s"
                            )
                        bad = BAD_TAGS & set(info.get("tags", {}))
                        if bad:
                            failures.append(f"{label}: metadata tags remain: {sorted(bad)}")
                    for key in ("poster", "captions", "transcript"):
                        if not video.get(key):
                            failures.append(f"{label}: no {key}")
                        elif not media_path(course, video[key]).is_file():
                            failures.append(f"{label}: {key} file missing")
                    if video.get("captions"):
                        text = media_path(course, video["captions"]).read_text(
                            encoding="utf-8", errors="replace"
                        )
                        if not text.startswith("WEBVTT"):
                            failures.append(f"{label}: captions are not WEBVTT")
                    if video.get("source_url") and not video["source_url"].startswith("https://"):
                        failures.append(f"{label}: source_url is not https")

    print(f"{total} video(s) checked")
    if failures:
        for failure in failures:
            print("  -", failure)
        return 1
    print("Media check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
