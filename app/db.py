"""Local SQLite store. One file, owner-only, no network, no telemetry."""

from __future__ import annotations

import contextlib
import json
import os
import re
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "loop.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS progress (
    course   TEXT NOT NULL,
    session  TEXT NOT NULL,
    done_at  TEXT NOT NULL,
    PRIMARY KEY (course, session)
);

CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL DEFAULT '',
    body       TEXT NOT NULL DEFAULT '',
    kind       TEXT NOT NULL DEFAULT 'session',
    course     TEXT NOT NULL DEFAULT '',
    session    TEXT NOT NULL DEFAULT '',
    tags       TEXT NOT NULL DEFAULT '',
    pinned     INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_notes_updated ON notes(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_notes_session ON notes(course, session);

CREATE TABLE IF NOT EXISTS reviews (
    card_id       TEXT PRIMARY KEY,
    course        TEXT NOT NULL,
    ease          REAL NOT NULL DEFAULT 2.5,
    interval_days REAL NOT NULL DEFAULT 0,
    due           TEXT NOT NULL,
    reps          INTEGER NOT NULL DEFAULT 0,
    lapses        INTEGER NOT NULL DEFAULT 0,
    last          TEXT
);

CREATE TABLE IF NOT EXISTS activity (
    day    TEXT PRIMARY KEY,
    events INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS drill_results (
    drill_id TEXT NOT NULL,
    day      TEXT NOT NULL,
    correct  INTEGER NOT NULL,
    PRIMARY KEY (drill_id, day)
);

CREATE TABLE IF NOT EXISTS roadmaps (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT UNIQUE,
    title      TEXT NOT NULL,
    subtitle   TEXT NOT NULL DEFAULT '',
    accent     TEXT NOT NULL DEFAULT '#ffc45c',
    position   INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS milestones (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    roadmap_id INTEGER NOT NULL REFERENCES roadmaps(id) ON DELETE CASCADE,
    title      TEXT NOT NULL,
    note       TEXT NOT NULL DEFAULT '',
    position   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS roadmap_nodes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    milestone_id INTEGER NOT NULL REFERENCES milestones(id) ON DELETE CASCADE,
    title        TEXT NOT NULL,
    url          TEXT NOT NULL DEFAULT '',
    note         TEXT NOT NULL DEFAULT '',
    course       TEXT NOT NULL DEFAULT '',
    session      TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL DEFAULT 'todo',
    position     INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_milestones_roadmap ON milestones(roadmap_id);
CREATE INDEX IF NOT EXISTS idx_nodes_milestone    ON roadmap_nodes(milestone_id);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    course      TEXT NOT NULL,
    assessment  TEXT NOT NULL,
    kind        TEXT NOT NULL,
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    score       REAL NOT NULL DEFAULT 0,
    max_score   REAL NOT NULL DEFAULT 0,
    passed      INTEGER NOT NULL DEFAULT 0,
    answers     TEXT NOT NULL DEFAULT '{}',
    detail      TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_quiz_course ON quiz_attempts(course, assessment);

CREATE TABLE IF NOT EXISTS problem_attempts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    course     TEXT NOT NULL,
    problem    TEXT NOT NULL,
    language   TEXT NOT NULL DEFAULT 'python',
    code       TEXT NOT NULL DEFAULT '',
    status     TEXT NOT NULL,
    passed     INTEGER NOT NULL DEFAULT 0,
    runtime_ms INTEGER NOT NULL DEFAULT 0,
    detail     TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_problem_course ON problem_attempts(course, problem);
"""

NOTE_KINDS = {"session", "daily", "scratch"}
NODE_STATUS = {"todo", "doing", "done"}
MAX_BODY = 50_000
MAX_TITLE = 200


# ------------------------------------------------------------------ plumbing
def connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    with contextlib.suppress(OSError):
        os.chmod(DATA_DIR, 0o700)
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    return con


def init() -> None:
    con = connect()
    # Early dev builds used a one-note-per-session table with no id column.
    cols = [r["name"] for r in con.execute("PRAGMA table_info(notes)").fetchall()]
    if cols and "id" not in cols:
        con.execute("DROP TABLE notes")
    con.executescript(SCHEMA)
    con.commit()
    con.close()
    with contextlib.suppress(OSError):
        os.chmod(DB_PATH, 0o600)


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _bump(con: sqlite3.Connection) -> None:
    con.execute(
        "INSERT INTO activity(day, events) VALUES(?, 1) "
        "ON CONFLICT(day) DO UPDATE SET events = events + 1",
        (_today(),),
    )


def _clip(text: Any, limit: int) -> str:
    return str(text or "")[:limit]


# ---------------------------------------------------------------- progress
def set_progress(course: str, session: str, done: bool) -> bool:
    con = connect()
    if done:
        con.execute(
            "INSERT INTO progress(course, session, done_at) VALUES(?,?,?) "
            "ON CONFLICT(course, session) DO UPDATE SET done_at = excluded.done_at",
            (course, session, _now()),
        )
    else:
        con.execute("DELETE FROM progress WHERE course=? AND session=?", (course, session))
    _bump(con)
    con.commit()
    con.close()
    return done


def is_done(course: str, session: str) -> bool:
    con = connect()
    row = con.execute(
        "SELECT 1 FROM progress WHERE course=? AND session=?", (course, session)
    ).fetchone()
    con.close()
    return row is not None


def progress_map() -> dict[str, list[str]]:
    con = connect()
    rows = con.execute("SELECT course, session FROM progress").fetchall()
    con.close()
    out: dict[str, list[str]] = {}
    for r in rows:
        out.setdefault(r["course"], []).append(r["session"])
    return out


# ------------------------------------------------------------------- notes
def _norm_tags(raw: str) -> str:
    seen: list[str] = []
    for part in str(raw or "").split(","):
        tag = part.strip().lower()[:32]
        if tag and tag not in seen:
            seen.append(tag)
    return ", ".join(seen[:8])


def _note(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    d["pinned"] = bool(d.get("pinned"))
    return d


def _excerpt(body: str, limit: int = 160) -> str:
    text = re.sub(r"```.*?```", " ", body, flags=re.S)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.M)
    text = re.sub(r"[*_`>\[\]()!]", "", text)
    text = " ".join(text.split())
    return text[:limit] + ("…" if len(text) > limit else "")


def _summary(row: sqlite3.Row) -> dict[str, Any]:
    d = _note(row)
    body = d.pop("body", "")
    d["excerpt"] = _excerpt(body)
    if not d["title"]:
        first = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
        d["title"] = _excerpt(first, 80) or "Untitled"
    return d


def list_notes(
    q: str = "",
    tag: str = "",
    kind: str = "",
    course: str = "",
    session: str = "",
    pinned: bool | None = None,
) -> list[dict[str, Any]]:
    where: list[str] = []
    args: list[Any] = []
    if q:
        where.append("(title LIKE ? OR body LIKE ? OR tags LIKE ?)")
        args += [f"%{q}%"] * 3
    if tag:
        where.append("(',' || replace(tags, ', ', ',') || ',') LIKE ?")
        args.append(f"%,{tag.strip().lower()[:32]},%")
    if kind:
        where.append("kind=?")
        args.append(kind)
    if course:
        where.append("course=?")
        args.append(course)
    if session:
        where.append("session=?")
        args.append(session)
    if pinned is not None:
        where.append("pinned=?")
        args.append(1 if pinned else 0)
    sql = "SELECT * FROM notes"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY pinned DESC, updated_at DESC, id DESC"
    con = connect()
    rows = con.execute(sql, args).fetchall()
    con.close()
    return [_summary(r) for r in rows]


def get_note(note_id: int) -> dict[str, Any] | None:
    con = connect()
    row = con.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
    con.close()
    return _note(row) if row else None


def create_note(
    title: str = "",
    body: str = "",
    kind: str = "session",
    course: str = "",
    session: str = "",
    tags: str = "",
    pinned: bool = False,
) -> dict[str, Any]:
    kind = kind if kind in NOTE_KINDS else "scratch"
    title = _clip(title, MAX_TITLE)
    if kind == "daily" and not title:
        title = _today()
    if kind == "session" and not (course and session):
        kind = "scratch"
    now = _now()
    con = connect()
    cur = con.execute(
        "INSERT INTO notes"
        "(title, body, kind, course, session, tags, pinned, created_at, updated_at) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        (
            title,
            _clip(body, MAX_BODY),
            kind,
            _clip(course, 120),
            _clip(session, 120),
            _norm_tags(tags),
            1 if pinned else 0,
            now,
            now,
        ),
    )
    _bump(con)
    con.commit()
    note = con.execute("SELECT * FROM notes WHERE id=?", (cur.lastrowid,)).fetchone()
    con.close()
    return _note(note)


def update_note(note_id: int, **fields: Any) -> dict[str, Any] | None:
    allowed = {"title", "body", "tags", "pinned", "course", "session", "kind"}
    sets: list[str] = []
    args: list[Any] = []
    for key, value in fields.items():
        if key not in allowed or value is None:
            continue
        if key == "title":
            value = _clip(value, MAX_TITLE)
        elif key == "body":
            value = _clip(value, MAX_BODY)
        elif key == "tags":
            value = _norm_tags(value)
        elif key == "pinned":
            value = 1 if value else 0
        elif key == "kind":
            value = value if value in NOTE_KINDS else "scratch"
        elif key in {"course", "session"}:
            value = _clip(value, 120)
        sets.append(f"{key}=?")
        args.append(value)
    if not sets:
        return get_note(note_id)
    sets.append("updated_at=?")
    args.append(_now())
    args.append(note_id)
    con = connect()
    con.execute(f"UPDATE notes SET {', '.join(sets)} WHERE id=?", args)
    _bump(con)
    con.commit()
    row = con.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
    con.close()
    return _note(row) if row else None


def delete_note(note_id: int) -> bool:
    con = connect()
    cur = con.execute("DELETE FROM notes WHERE id=?", (note_id,))
    con.commit()
    con.close()
    return cur.rowcount > 0


def session_notes(course: str, session: str) -> list[dict[str, Any]]:
    con = connect()
    rows = con.execute(
        "SELECT * FROM notes WHERE kind='session' AND course=? AND session=? "
        "ORDER BY updated_at DESC, id DESC",
        (course, session),
    ).fetchall()
    con.close()
    return [_note(r) for r in rows]


def primary_session_note(course: str, session: str) -> dict[str, Any] | None:
    con = connect()
    row = con.execute(
        "SELECT * FROM notes WHERE kind='session' AND course=? AND session=? "
        "ORDER BY id ASC LIMIT 1",
        (course, session),
    ).fetchone()
    con.close()
    return _note(row) if row else None


def save_primary_session_note(course: str, session: str, body: str) -> dict[str, Any]:
    existing = primary_session_note(course, session)
    if existing:
        return update_note(existing["id"], body=body) or existing
    return create_note(kind="session", course=course, session=session, body=body)


def daily_note(day: str | None = None) -> dict[str, Any]:
    day = day or _today()
    con = connect()
    row = con.execute(
        "SELECT * FROM notes WHERE kind='daily' AND title=? ORDER BY id ASC LIMIT 1", (day,)
    ).fetchone()
    con.close()
    if row:
        return _note(row)
    return create_note(title=day, kind="daily")


def notes_count() -> int:
    con = connect()
    n = con.execute("SELECT COUNT(*) AS n FROM notes").fetchone()["n"]
    con.close()
    return n


def tags() -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for note in list_notes():
        for tag in str(note.get("tags") or "").split(","):
            tag = tag.strip()
            if tag:
                counts[tag] = counts.get(tag, 0) + 1
    return [
        {"tag": t, "count": c}
        for t, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
    ]


def export_notes_md() -> str:
    con = connect()
    rows = con.execute("SELECT * FROM notes ORDER BY updated_at ASC, id ASC").fetchall()
    con.close()
    chunks: list[str] = []
    for r in rows:
        note = _note(r)
        title = note["title"] or "Untitled"
        meta = []
        if note["course"]:
            meta.append(f"{note['course']} / {note['session']}")
        if note["tags"]:
            meta.append(f"tags: {note['tags']}")
        meta.append(note["updated_at"])
        chunks.append(f"# {title}\n*{' · '.join(meta)}*\n\n{note['body'].rstrip()}\n\n---\n")
    return "\n".join(chunks)


def note_search_count() -> int:
    return notes_count()


# --------------------------------------------------------------- flashcards
def card_states(course: str) -> dict[str, dict]:
    con = connect()
    rows = con.execute("SELECT * FROM reviews WHERE course=?", (course,)).fetchall()
    con.close()
    return {r["card_id"]: dict(r) for r in rows}


def grade_card(course: str, card_id: str, grade: int) -> dict:
    """grade: 0 again, 1 hard, 2 good, 3 easy."""
    now = datetime.now(UTC)
    con = connect()
    row = con.execute("SELECT * FROM reviews WHERE card_id=?", (card_id,)).fetchone()
    ease = row["ease"] if row else 2.5
    interval = row["interval_days"] if row else 0.0
    reps = (row["reps"] if row else 0) + 1
    lapses = row["lapses"] if row else 0

    if grade <= 0:
        interval, ease, lapses = 0.0, max(1.3, ease - 0.2), lapses + 1
        due = now + timedelta(minutes=10)
    elif grade == 1:
        interval = max(1.0, interval * 1.2)
        ease = max(1.3, ease - 0.15)
        due = now + timedelta(days=interval)
    elif grade == 2:
        interval = 1.0 if interval == 0 else interval * ease
        due = now + timedelta(days=interval)
    else:
        interval = 3.0 if interval == 0 else interval * ease * 1.3
        ease = min(3.4, ease + 0.15)
        due = now + timedelta(days=interval)

    con.execute(
        "INSERT INTO reviews(card_id, course, ease, interval_days, due, reps, lapses, last) "
        "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(card_id) DO UPDATE SET "
        "ease=excluded.ease, interval_days=excluded.interval_days, due=excluded.due, "
        "reps=excluded.reps, lapses=excluded.lapses, last=excluded.last",
        (card_id, course, ease, interval, due.isoformat(), reps, lapses, _now()),
    )
    _bump(con)
    con.commit()
    con.close()
    return {
        "due": due.isoformat(),
        "interval": round(interval, 1),
        "ease": round(ease, 2),
        "reps": reps,
    }


def cards_reviewed() -> int:
    con = connect()
    n = con.execute("SELECT COALESCE(SUM(reps),0) AS n FROM reviews").fetchone()["n"]
    con.close()
    return int(n)


# ------------------------------------------------------------------ drills
def save_drill(drill_id: str, correct: bool) -> None:
    con = connect()
    con.execute(
        "INSERT INTO drill_results(drill_id, day, correct) VALUES(?,?,?) "
        "ON CONFLICT(drill_id, day) DO UPDATE SET correct=excluded.correct",
        (drill_id, _today(), 1 if correct else 0),
    )
    _bump(con)
    con.commit()
    con.close()


def drill_stats() -> dict:
    con = connect()
    rows = con.execute(
        "SELECT COUNT(*) AS n, COALESCE(SUM(correct),0) AS c FROM drill_results"
    ).fetchone()
    con.close()
    return {"attempts": rows["n"], "correct": rows["c"]}


# -------------------------------------------------------------------- stats
def activity(days: int = 200) -> dict[str, int]:
    con = connect()
    rows = con.execute(
        "SELECT day, events FROM activity ORDER BY day DESC LIMIT ?", (days,)
    ).fetchall()
    con.close()
    return {r["day"]: r["events"] for r in rows}


def streak() -> int:
    con = connect()
    rows = con.execute("SELECT day FROM activity").fetchall()
    con.close()
    have = {r["day"] for r in rows}
    if not have:
        return 0
    d = datetime.now().date()
    if d.isoformat() not in have:
        d -= timedelta(days=1)
    n = 0
    while d.isoformat() in have:
        n += 1
        d -= timedelta(days=1)
    return n


# ----------------------------------------------------------------- roadmaps
def _roadmap_row(row: sqlite3.Row) -> dict[str, Any]:
    return dict(row)


def _node(row: sqlite3.Row) -> dict[str, Any]:
    return dict(row)


def roadmaps() -> list[dict[str, Any]]:
    con = connect()
    rs = con.execute("SELECT * FROM roadmaps ORDER BY position, id").fetchall()
    out: list[dict[str, Any]] = []
    for r in rs:
        rm = _roadmap_row(r)
        ms = con.execute(
            "SELECT * FROM milestones WHERE roadmap_id=? ORDER BY position, id", (r["id"],)
        ).fetchall()
        rm["milestones"] = []
        for m in ms:
            md = dict(m)
            nodes = con.execute(
                "SELECT * FROM roadmap_nodes WHERE milestone_id=? ORDER BY position, id",
                (m["id"],),
            ).fetchall()
            md["nodes"] = [_node(n) for n in nodes]
            rm["milestones"].append(md)
        out.append(rm)
    con.close()
    return out


def roadmap(roadmap_id: int) -> dict[str, Any] | None:
    return next((r for r in roadmaps() if r["id"] == roadmap_id), None)


def create_roadmap(title: str, subtitle: str = "", accent: str = "#ffc45c") -> dict[str, Any]:
    now = _now()
    con = connect()
    cur = con.execute(
        "INSERT INTO roadmaps(slug, title, subtitle, accent, position, created_at) "
        "VALUES(?,?,?,?,?,?)",
        (None, _clip(title, MAX_TITLE) or "Untitled roadmap", _clip(subtitle, 400), accent, 0, now),
    )
    rid = cur.lastrowid
    con.execute(
        "INSERT INTO milestones(roadmap_id, title, note, position) VALUES(?,?,?,?)",
        (rid, "Milestone 1", "", 0),
    )
    con.commit()
    con.close()
    return roadmap(rid) or {}


def update_roadmap(roadmap_id: int, **fields: Any) -> dict[str, Any] | None:
    allowed = {"title", "subtitle", "accent", "position"}
    sets, args = [], []
    for key, value in fields.items():
        if key in allowed and value is not None:
            sets.append(f"{key}=?")
            args.append(value)
    if sets:
        args.append(roadmap_id)
        con = connect()
        con.execute(f"UPDATE roadmaps SET {', '.join(sets)} WHERE id=?", args)
        con.commit()
        con.close()
    return roadmap(roadmap_id)


def delete_roadmap(roadmap_id: int) -> bool:
    con = connect()
    cur = con.execute("DELETE FROM roadmaps WHERE id=?", (roadmap_id,))
    con.commit()
    con.close()
    return cur.rowcount > 0


def create_milestone(roadmap_id: int, title: str, note: str = "") -> dict[str, Any] | None:
    con = connect()
    pos = con.execute(
        "SELECT COALESCE(MAX(position), -10) + 10 AS p FROM milestones WHERE roadmap_id=?",
        (roadmap_id,),
    ).fetchone()["p"]
    cur = con.execute(
        "INSERT INTO milestones(roadmap_id, title, note, position) VALUES(?,?,?,?)",
        (roadmap_id, _clip(title, MAX_TITLE) or "Milestone", _clip(note, 2000), pos),
    )
    con.commit()
    row = con.execute("SELECT * FROM milestones WHERE id=?", (cur.lastrowid,)).fetchone()
    con.close()
    if not row:
        return None
    out = dict(row)
    out["nodes"] = []
    return out


def update_milestone(milestone_id: int, **fields: Any) -> dict[str, Any] | None:
    allowed = {"title", "note", "position", "roadmap_id"}
    sets, args = [], []
    for key, value in fields.items():
        if key in allowed and value is not None:
            sets.append(f"{key}=?")
            args.append(value)
    if sets:
        args.append(milestone_id)
        con = connect()
        con.execute(f"UPDATE milestones SET {', '.join(sets)} WHERE id=?", args)
        con.commit()
        con.close()
    con = connect()
    row = con.execute("SELECT * FROM milestones WHERE id=?", (milestone_id,)).fetchone()
    nodes = con.execute(
        "SELECT * FROM roadmap_nodes WHERE milestone_id=? ORDER BY position, id", (milestone_id,)
    ).fetchall()
    con.close()
    if not row:
        return None
    out = dict(row)
    out["nodes"] = [dict(n) for n in nodes]
    return out


def delete_milestone(milestone_id: int) -> bool:
    con = connect()
    cur = con.execute("DELETE FROM milestones WHERE id=?", (milestone_id,))
    con.commit()
    con.close()
    return cur.rowcount > 0


def create_node(
    milestone_id: int,
    title: str,
    url: str = "",
    note: str = "",
    course: str = "",
    session: str = "",
) -> dict[str, Any] | None:
    con = connect()
    pos = con.execute(
        "SELECT COALESCE(MAX(position), -10) + 10 AS p FROM roadmap_nodes WHERE milestone_id=?",
        (milestone_id,),
    ).fetchone()["p"]
    cur = con.execute(
        "INSERT INTO roadmap_nodes"
        "(milestone_id, title, url, note, course, session, status, position) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (
            milestone_id,
            _clip(title, MAX_TITLE) or "Untitled node",
            _clip(url, 2000),
            _clip(note, 4000),
            _clip(course, 120),
            _clip(session, 120),
            "todo",
            pos,
        ),
    )
    con.commit()
    row = con.execute("SELECT * FROM roadmap_nodes WHERE id=?", (cur.lastrowid,)).fetchone()
    con.close()
    return dict(row) if row else None


def update_node(node_id: int, **fields: Any) -> dict[str, Any] | None:
    allowed = {"title", "url", "note", "status", "position", "milestone_id", "course", "session"}
    sets, args = [], []
    for key, value in fields.items():
        if key not in allowed or value is None:
            continue
        if key == "status" and value not in NODE_STATUS:
            value = "todo"
        sets.append(f"{key}=?")
        args.append(value)
    if sets:
        args.append(node_id)
        con = connect()
        con.execute(f"UPDATE roadmap_nodes SET {', '.join(sets)} WHERE id=?", args)
        con.commit()
        con.close()
    con = connect()
    row = con.execute("SELECT * FROM roadmap_nodes WHERE id=?", (node_id,)).fetchone()
    con.close()
    return dict(row) if row else None


def delete_node(node_id: int) -> bool:
    con = connect()
    cur = con.execute("DELETE FROM roadmap_nodes WHERE id=?", (node_id,))
    con.commit()
    con.close()
    return cur.rowcount > 0


def _insert_roadmap(con: sqlite3.Connection, seed: dict[str, Any], position: int) -> int:
    cur = con.execute(
        "INSERT INTO roadmaps(slug, title, subtitle, accent, position, created_at) "
        "VALUES(?,?,?,?,?,?)",
        (
            seed.get("slug"),
            seed.get("title", "Untitled roadmap"),
            seed.get("subtitle", ""),
            seed.get("accent", "#ffc45c"),
            position,
            _now(),
        ),
    )
    rid = int(cur.lastrowid or 0)
    for j, m in enumerate(seed.get("milestones", []) or []):
        mcur = con.execute(
            "INSERT INTO milestones(roadmap_id, title, note, position) VALUES(?,?,?,?)",
            (rid, m.get("title", "Milestone"), m.get("note", ""), j * 10),
        )
        mid = mcur.lastrowid
        for k, n in enumerate(m.get("nodes", []) or []):
            con.execute(
                "INSERT INTO roadmap_nodes"
                "(milestone_id, title, url, note, course, session, status, position) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (
                    mid,
                    n.get("title", "Untitled node"),
                    n.get("url", ""),
                    n.get("note", ""),
                    n.get("course", ""),
                    n.get("session", ""),
                    n.get("status", "todo"),
                    k * 10,
                ),
            )
    return rid


def seed_roadmaps(seeds: list[dict[str, Any]]) -> bool:
    con = connect()
    count = con.execute("SELECT COUNT(*) AS n FROM roadmaps").fetchone()["n"]
    if count:
        con.close()
        return False
    for i, seed in enumerate(seeds):
        _insert_roadmap(con, seed, i * 10)
    con.commit()
    con.close()
    return True


def import_roadmaps(
    seeds: list[dict[str, Any]], add_missing: bool = False
) -> dict[str, list[str]]:
    """Add seed roadmaps by slug. Existing roadmaps are never overwritten.

    With ``add_missing``, milestones and nodes whose title is not already present
    are appended. That is additive only: a title that exists is left exactly as
    the user edited it.
    """
    report: dict[str, list[str]] = {"created": [], "updated": [], "skipped": [], "conflicts": []}
    con = connect()
    try:
        next_pos = con.execute(
            "SELECT COALESCE(MAX(position), -10) + 10 AS p FROM roadmaps"
        ).fetchone()["p"]
        seen: set[str] = set()
        for seed in seeds:
            slug = str(seed.get("slug") or "").strip()
            if not slug:
                report["conflicts"].append("a seed roadmap has no slug")
                continue
            if slug in seen:
                report["conflicts"].append(f"{slug}: duplicate slug in seed")
                continue
            seen.add(slug)
            row = con.execute("SELECT id FROM roadmaps WHERE slug=?", (slug,)).fetchone()
            if row is None:
                _insert_roadmap(con, seed, next_pos)
                next_pos += 10
                report["created"].append(slug)
                continue
            if not add_missing:
                report["skipped"].append(slug)
                continue
            rid = int(row["id"])
            added = 0
            existing_milestones = con.execute(
                "SELECT id, title FROM milestones WHERE roadmap_id=?", (rid,)
            ).fetchall()
            by_title = {str(m["title"]): int(m["id"]) for m in existing_milestones}
            mpos = con.execute(
                "SELECT COALESCE(MAX(position), -10) + 10 AS p FROM milestones WHERE roadmap_id=?",
                (rid,),
            ).fetchone()["p"]
            for m in seed.get("milestones", []) or []:
                title = str(m.get("title") or "Milestone")
                mid = by_title.get(title)
                if mid is None:
                    cur = con.execute(
                        "INSERT INTO milestones(roadmap_id, title, note, position) VALUES(?,?,?,?)",
                        (rid, title, m.get("note", ""), mpos),
                    )
                    mid = int(cur.lastrowid or 0)
                    mpos += 10
                    added += 1
                existing_nodes = {
                    (str(n["title"]), str(n["course"]), str(n["session"]))
                    for n in con.execute(
                        "SELECT title, course, session FROM roadmap_nodes WHERE milestone_id=?",
                        (mid,),
                    ).fetchall()
                }
                npos = con.execute(
                    "SELECT COALESCE(MAX(position), -10) + 10 AS p "
                    "FROM roadmap_nodes WHERE milestone_id=?",
                    (mid,),
                ).fetchone()["p"]
                for n in m.get("nodes", []) or []:
                    key = (
                        str(n.get("title") or "Untitled node"),
                        str(n.get("course") or ""),
                        str(n.get("session") or ""),
                    )
                    if key in existing_nodes:
                        continue
                    con.execute(
                        "INSERT INTO roadmap_nodes"
                        "(milestone_id, title, url, note, course, session, status, position) "
                        "VALUES(?,?,?,?,?,?,?,?)",
                        (
                            mid,
                            key[0],
                            n.get("url", ""),
                            n.get("note", ""),
                            key[1],
                            key[2],
                            n.get("status", "todo"),
                            npos,
                        ),
                    )
                    npos += 10
                    added += 1
            if added:
                report["updated"].append(f"{slug} (+{added})")
            else:
                report["skipped"].append(slug)
        con.commit()
    finally:
        con.close()
    return report


def roadmaps_yaml_data() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for r in roadmaps():
        item: dict[str, Any] = {
            "slug": r.get("slug") or f"roadmap-{r['id']}",
            "title": r["title"],
            "subtitle": r["subtitle"],
            "accent": r["accent"],
        }
        ms = []
        for m in r["milestones"]:
            md: dict[str, Any] = {"title": m["title"]}
            if m["note"]:
                md["note"] = m["note"]
            nodes = []
            for n in m["nodes"]:
                nd: dict[str, Any] = {"title": n["title"]}
                for key in ("course", "session", "url", "note", "status"):
                    if n.get(key):
                        nd[key] = n[key]
                nodes.append(nd)
            md["nodes"] = nodes
            ms.append(md)
        item["milestones"] = ms
        out.append(item)
    return out


# -------------------------------------------------------------- assessments
def _quiz(row: sqlite3.Row) -> dict[str, Any]:
    out = dict(row)
    try:
        out["answers"] = json.loads(out.get("answers") or "{}")
    except json.JSONDecodeError:
        out["answers"] = {}
    try:
        out["detail"] = json.loads(out.get("detail") or "{}")
    except json.JSONDecodeError:
        out["detail"] = {}
    out["passed"] = bool(out.get("passed"))
    return out


def create_quiz_attempt(
    course: str, assessment: str, kind: str, max_score: float
) -> dict[str, Any]:
    con = connect()
    cur = con.execute(
        "INSERT INTO quiz_attempts(course, assessment, kind, started_at, max_score) "
        "VALUES(?,?,?,?,?)",
        (course, assessment, kind, _now(), max_score),
    )
    _bump(con)
    con.commit()
    row = con.execute("SELECT * FROM quiz_attempts WHERE id=?", (cur.lastrowid,)).fetchone()
    con.close()
    return _quiz(row)


def get_quiz_attempt(attempt_id: int) -> dict[str, Any] | None:
    con = connect()
    row = con.execute("SELECT * FROM quiz_attempts WHERE id=?", (attempt_id,)).fetchone()
    con.close()
    return _quiz(row) if row else None


def open_quiz_attempt(course: str, assessment: str) -> dict[str, Any] | None:
    con = connect()
    row = con.execute(
        "SELECT * FROM quiz_attempts WHERE course=? AND assessment=? AND finished_at IS NULL "
        "ORDER BY id DESC LIMIT 1",
        (course, assessment),
    ).fetchone()
    con.close()
    return _quiz(row) if row else None


def finish_quiz_attempt(
    attempt_id: int,
    score: float,
    max_score: float,
    passed: bool,
    answers: dict[str, Any],
    detail: dict[str, Any],
) -> dict[str, Any] | None:
    con = connect()
    con.execute(
        "UPDATE quiz_attempts SET finished_at=?, score=?, max_score=?, passed=?, "
        "answers=?, detail=? WHERE id=? AND finished_at IS NULL",
        (
            _now(),
            score,
            max_score,
            1 if passed else 0,
            json.dumps(answers, ensure_ascii=False),
            json.dumps(detail, ensure_ascii=False),
            attempt_id,
        ),
    )
    _bump(con)
    con.commit()
    row = con.execute("SELECT * FROM quiz_attempts WHERE id=?", (attempt_id,)).fetchone()
    con.close()
    return _quiz(row) if row else None


def quiz_attempts(course: str, assessment: str | None = None) -> list[dict[str, Any]]:
    con = connect()
    if assessment:
        rows = con.execute(
            "SELECT * FROM quiz_attempts WHERE course=? AND assessment=? "
            "ORDER BY id DESC",
            (course, assessment),
        ).fetchall()
    else:
        rows = con.execute(
            "SELECT * FROM quiz_attempts WHERE course=? ORDER BY id DESC", (course,)
        ).fetchall()
    con.close()
    return [_quiz(r) for r in rows]


# ------------------------------------------------------------------- problems
def _problem_attempt(row: sqlite3.Row) -> dict[str, Any]:
    out = dict(row)
    try:
        out["detail"] = json.loads(out.get("detail") or "{}")
    except json.JSONDecodeError:
        out["detail"] = {}
    out["passed"] = bool(out.get("passed"))
    return out


def save_problem_attempt(
    course: str,
    problem: str,
    code: str,
    status: str,
    passed: bool,
    runtime_ms: int,
    detail: dict[str, Any],
) -> dict[str, Any]:
    con = connect()
    cur = con.execute(
        "INSERT INTO problem_attempts"
        "(course, problem, language, code, status, passed, runtime_ms, detail, created_at) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        (
            course,
            problem,
            "python",
            _clip(code, 100_000),
            status,
            1 if passed else 0,
            max(0, int(runtime_ms)),
            json.dumps(detail, ensure_ascii=False),
            _now(),
        ),
    )
    _bump(con)
    con.commit()
    row = con.execute("SELECT * FROM problem_attempts WHERE id=?", (cur.lastrowid,)).fetchone()
    con.close()
    return _problem_attempt(row)


def problem_attempts(course: str, problem: str) -> list[dict[str, Any]]:
    con = connect()
    rows = con.execute(
        "SELECT id, course, problem, language, status, passed, runtime_ms, created_at, detail "
        "FROM problem_attempts WHERE course=? AND problem=? ORDER BY id DESC LIMIT 50",
        (course, problem),
    ).fetchall()
    con.close()
    return [_problem_attempt(r) for r in rows]


def problem_solved(course: str) -> set[str]:
    con = connect()
    rows = con.execute(
        "SELECT DISTINCT problem FROM problem_attempts WHERE course=? AND passed=1",
        (course,),
    ).fetchall()
    con.close()
    return {r["problem"] for r in rows}


def delete_problem_attempt(attempt_id: int) -> bool:
    con = connect()
    cur = con.execute("DELETE FROM problem_attempts WHERE id=?", (attempt_id,))
    con.commit()
    con.close()
    return cur.rowcount > 0


# -------------------------------------------------------------------- export
def export_all() -> dict:
    con = connect()
    out = {
        t: [dict(r) for r in con.execute(f"SELECT * FROM {t}").fetchall()]
        for t in (
            "progress",
            "notes",
            "reviews",
            "activity",
            "drill_results",
            "quiz_attempts",
            "problem_attempts",
        )
    }
    con.close()
    out["roadmaps"] = roadmaps()
    return out


def reset() -> None:
    con = connect()
    for t in (
        "progress",
        "notes",
        "reviews",
        "activity",
        "drill_results",
        "quiz_attempts",
        "problem_attempts",
    ):
        con.execute(f"DELETE FROM {t}")
    con.commit()
    con.close()
