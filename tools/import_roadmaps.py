#!/usr/bin/env python3
"""Import roadmaps from content/roadmaps/seed.yaml into the local database.

    uv run python tools/import_roadmaps.py              # show the plan, write nothing
    uv run python tools/import_roadmaps.py --apply      # create missing roadmaps
    uv run python tools/import_roadmaps.py --apply --add-missing
                                                       # also append unseen milestones/nodes

The seed file is only read on a fresh database. This tool is how an existing
database receives a new path. Matching is by roadmap slug; existing roadmaps are
never renamed or overwritten, and a title that already exists is left alone even
with --add-missing.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import content, db  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="write changes to the database")
    ap.add_argument(
        "--add-missing",
        action="store_true",
        help="append seed milestones/nodes that are not already present",
    )
    args = ap.parse_args()

    seeds = content.roadmap_seed()
    if not seeds:
        print("import_roadmaps: content/roadmaps/seed.yaml is missing or empty")
        return 1

    if not db.DB_PATH.exists() and not args.apply:
        print(f"database: {db.DB_PATH} does not exist yet")
        for s in seeds:
            print(f"  create  {s.get('slug')}: {s.get('title', '')}")
        print("\ndry run: the app seeds this file on first start. Nothing written.")
        return 0

    db.init()
    existing = {str(r.get("slug") or ""): r for r in db.roadmaps()}
    new = [s for s in seeds if str(s.get("slug") or "") not in existing]
    old = [s for s in seeds if str(s.get("slug") or "") in existing]

    print(f"seed: {len(seeds)} roadmap(s); database: {len(existing)}")
    for s in new:
        print(f"  create  {s.get('slug')}: {s.get('title', '')}")
    for s in old:
        print(f"  exists  {s.get('slug')}: {s.get('title', '')}")

    if not args.apply:
        print("\ndry run: nothing written. Re-run with --apply.")
        return 0

    report = db.import_roadmaps(seeds, add_missing=args.add_missing)
    for key in ("created", "updated", "skipped", "conflicts"):
        for item in report[key]:
            print(f"  {key[:-1]:8} {item}")
    if report["conflicts"]:
        print("import_roadmaps: conflicts were reported; nothing was overwritten")
        return 1
    print("import_roadmaps: done. Restart the server or refresh the page.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
