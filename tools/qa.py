#!/usr/bin/env python3
"""End-to-end QA against a running server.

    uv run python tools/qa.py --base http://127.0.0.1:8420

Checks every course and session the bootstrap advertises: the route resolves,
the payload has an objective, a rendered body, done-when criteria, and at least
two sources. Also verifies the exports are present and parse.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request

REQUIRED = ("objective", "title", "done_when", "sources")


def get(base: str, path: str):
    req = urllib.request.Request(base + path, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.status, json.loads(resp.read().decode())


def text(base: str, path: str) -> str:
    with urllib.request.urlopen(base + path, timeout=15) as resp:
        return resp.read().decode()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8420")
    args = ap.parse_args()
    base = args.base.rstrip("/")

    status, boot = get(base, "/api/bootstrap")
    if status != 200:
        print("bootstrap failed", status)
        return 1

    failures: list[str] = []
    courses = boot.get("courses", [])
    if not courses:
        failures.append("no courses in bootstrap")

    total = 0
    for course in courses:
        slug = course["slug"]
        if not course.get("weeks"):
            failures.append(f"{slug}: no weeks")
        seen: set[str] = set()
        for week in course.get("weeks", []):
            for sess in week.get("sessions", []):
                total += 1
                sslug = sess["slug"]
                if sslug in seen:
                    failures.append(f"{slug}: duplicate session slug {sslug}")
                seen.add(sslug)
                try:
                    _, data = get(base, f"/api/session/{slug}/{sslug}")
                except Exception as exc:
                    failures.append(f"{slug}/{sslug}: fetch failed ({exc})")
                    continue
                meta = data.get("session", {})
                for key in REQUIRED:
                    if not meta.get(key):
                        failures.append(f"{slug}/{sslug}: missing {key}")
                if len(meta.get("sources", [])) < 2:
                    failures.append(f"{slug}/{sslug}: fewer than 2 sources")
                if not data.get("html", "").strip():
                    failures.append(f"{slug}/{sslug}: empty html")
                for video in data.get("videos", []):
                    for key in ("src", "poster", "captions", "transcript"):
                        url = video.get(key)
                        if not url:
                            continue
                        try:
                            req = urllib.request.Request(
                                base + url, headers={"Range": "bytes=0-1"}
                            )
                            with urllib.request.urlopen(req, timeout=10) as resp:
                                if resp.status not in (200, 206):
                                    failures.append(f"{slug}/{sslug}: {key} {resp.status}")
                        except Exception as exc:
                            failures.append(f"{slug}/{sslug}: {key} fetch failed ({exc})")

        try:
            _, alist = get(base, f"/api/assessments/{slug}")
        except Exception as exc:
            failures.append(f"{slug}: assessments failed ({exc})")
            alist = {"assessments": []}
        for a in alist.get("assessments", []):
            try:
                _, detail = get(base, f"/api/assessments/{slug}/{a['id']}")
            except Exception as exc:
                failures.append(f"{slug}/{a['id']}: fetch failed ({exc})")
                continue
            for q in detail.get("assessment", {}).get("questions", []):
                leaked = {"answer", "explanation", "aliases"} & set(q)
                if leaked:
                    failures.append(f"{slug}/{a['id']}/{q.get('id')}: leaks {sorted(leaked)}")

        try:
            _, plist = get(base, f"/api/problems?course={slug}")
        except Exception as exc:
            failures.append(f"{slug}: problems failed ({exc})")
            plist = {"problems": []}
        for p in plist.get("problems", []):
            try:
                _, pdata = get(base, f"/api/problems/{p['id']}")
            except Exception as exc:
                failures.append(f"{slug}/{p['id']}: fetch failed ({exc})")
                continue
            problem = pdata.get("problem", {})
            if "solution" in problem:
                failures.append(f"{slug}/{p['id']}: solution leaked")
            if len(problem.get("cases", [])) < 2:
                failures.append(f"{slug}/{p['id']}: fewer than 2 visible cases")
            if problem.get("hidden_count", 0) < 2:
                failures.append(f"{slug}/{p['id']}: fewer than 2 hidden cases")

    for path in ("/api/notes/export", "/api/roadmaps/export"):
        try:
            body = text(base, path)
            # An empty notes export is valid before the first note is written.
            if path.endswith("roadmaps/export") and not body.strip():
                failures.append(f"{path}: empty")
        except Exception as exc:
            failures.append(f"{path}: {exc}")

    print(f"{len(courses)} courses, {total} sessions checked")
    if failures:
        print(f"\n{len(failures)} problem(s):")
        for f in failures:
            print("  -", f)
        return 1
    print("QA passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
