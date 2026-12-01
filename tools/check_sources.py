#!/usr/bin/env python3
"""Check every `sources:` URL under content/ for link rot.

Usage:
    uv run python tools/check_sources.py            # network check
    uv run python tools/check_sources.py --list     # print, do not fetch

Exits non-zero if any URL is dead. Known 403-to-scripts hosts are reported as
`blocked` and do not fail the run (a browser still loads them).
"""

from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"

# Hosts that return 403 to non-browser clients but load fine in a browser.
ALLOW_BLOCKED = {
    "nvd.nist.gov",
    "wiki.osdev.org",
    "www.cloudflare.com",
    "www.gnu.org",
    "attack.mitre.org",
    "portswigger.net",
    "forum.nim-lang.org",
}
UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126 Safari/537.36"
)


def split_front(text: str) -> dict:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            return yaml.safe_load(parts[1]) or {}
    return {}


def urls() -> list[tuple[str, str]]:
    """(label, url) for every source in every markdown and course.yaml file."""
    found: list[tuple[str, str]] = []
    for path in sorted(CONTENT.rglob("*.md")):
        meta = split_front(path.read_text(encoding="utf-8"))
        for src in meta.get("sources", []) or []:
            if isinstance(src, dict) and src.get("url"):
                found.append((str(path.relative_to(ROOT)), src["url"]))
    for path in sorted(CONTENT.rglob("course.yaml")):
        try:
            cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            print(f"warning: {path.relative_to(ROOT)} is not valid YAML: {exc}", file=sys.stderr)
            continue
        for week in cfg.get("weeks", []) or []:
            for sess in week.get("sessions", []) or []:
                for src in sess.get("sources", []) or []:
                    if isinstance(src, dict) and src.get("url"):
                        label = f"{path.relative_to(ROOT)}::{sess.get('slug')}"
                        found.append((label, src["url"]))
    # de-duplicate identical URLs while keeping the first label
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for label, url in found:
        if url not in seen:
            seen.add(url)
            out.append((label, url))
    return out


def fetch(url: str) -> tuple[str, int]:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return "ok", resp.status
    except urllib.error.HTTPError as exc:
        if exc.code in (400, 403, 404, 405, 501):
            # Some hosts reject HEAD or bot-like requests. Retry as a ranged
            # GET the way a browser would before calling the link dead.
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": "bytes=0-2048"})
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    return "ok", resp.status
            except urllib.error.HTTPError as exc2:
                if host(url) in ALLOW_BLOCKED:
                    return "blocked", exc2.code
                return "dead", exc2.code
            except Exception:
                if host(url) in ALLOW_BLOCKED:
                    return "blocked", exc.code
                return "dead", exc.code
        return "dead", exc.code
    except urllib.error.URLError as exc:
        return "dead", 0 if not exc.reason else 0
    except Exception:
        return "dead", 0


def host(url: str) -> str:
    return url.split("//", 1)[-1].split("/", 1)[0].lower()


def main() -> int:
    ap = argparse.ArgumentParser(description="Check content source URLs.")
    ap.add_argument("--list", action="store_true", help="print URLs without fetching")
    args = ap.parse_args()

    items = urls()
    if not items:
        print("no sources found")
        return 0
    if args.list:
        for label, url in items:
            print(f"{label}\t{url}")
        print(f"\n{len(items)} unique URLs")
        return 0

    dead = 0
    for label, url in items:
        state, code = fetch(url)
        print(f"{state:7} {code if code else '-':>3}  {label}\n        {url}")
        if state == "dead":
            dead += 1
    print(f"\n{len(items) - dead}/{len(items)} reachable")
    if dead:
        print(f"{dead} dead link(s) — a dead link is a content bug.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
