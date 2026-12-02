"""The Loop — a private, local course site.

Binds to 127.0.0.1 only. No CDN, no fonts, no analytics, no outbound requests.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import assessments, content, db, judge, problems, render

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
MEDIA_TYPES = {
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".vtt": "text/vtt; charset=utf-8",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".md": "text/markdown; charset=utf-8",
}

app = FastAPI(title="The Loop", docs_url=None, redoc_url=None, openapi_url=None)
db.init()
db.seed_roadmaps(content.roadmap_seed())
judge.sweep()


@app.middleware("http")
async def harden(request, call_next):
    if request.url.path.startswith("/api/problems"):
        try:
            length = int(request.headers.get("content-length") or 0)
        except ValueError:
            length = 0
        if length > 131_072:
            return JSONResponse({"detail": "request body too large"}, status_code=413)
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "media-src 'self'; script-src 'self'; connect-src 'self'; font-src 'self'; "
        "form-action 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    return resp


# ------------------------------------------------------------------ payloads
class ProgressIn(BaseModel):
    course: str
    session: str
    done: bool


class NoteCreate(BaseModel):
    title: str = ""
    body: str = ""
    kind: str = "session"
    course: str = ""
    session: str = ""
    tags: str = ""
    pinned: bool = False


class NotePatch(BaseModel):
    title: str | None = None
    body: str | None = None
    tags: str | None = None
    pinned: bool | None = None
    course: str | None = None
    session: str | None = None
    kind: str | None = None


class ReviewIn(BaseModel):
    course: str
    card_id: str
    grade: int = Field(ge=0, le=3)


class DrillIn(BaseModel):
    drill_id: str
    correct: bool


class RenderIn(BaseModel):
    body: str = ""


class RoadmapIn(BaseModel):
    title: str
    subtitle: str = ""
    accent: str = "#ffc45c"


class RoadmapPatch(BaseModel):
    title: str | None = None
    subtitle: str | None = None
    accent: str | None = None
    position: int | None = None


class MilestoneIn(BaseModel):
    title: str
    note: str = ""


class MilestonePatch(BaseModel):
    title: str | None = None
    note: str | None = None
    position: int | None = None


class NodeIn(BaseModel):
    title: str
    url: str = ""
    note: str = ""
    course: str = ""
    session: str = ""


class NodePatch(BaseModel):
    title: str | None = None
    url: str | None = None
    note: str | None = None
    status: str | None = None
    position: int | None = None
    milestone_id: int | None = None
    course: str | None = None
    session: str | None = None


class AttemptStartIn(BaseModel):
    practice: bool = False


class QuizSubmitIn(BaseModel):
    attempt_id: int | None = None
    answers: dict[str, Any] = Field(default_factory=dict)
    practice: bool = False


class CodeIn(BaseModel):
    code: str = ""


class SolutionIn(BaseModel):
    confirm: bool = False


# -------------------------------------------------------------------- helpers
def _outline(course: dict[str, Any], done: set[str]) -> dict[str, Any]:
    weeks = []
    total = done_n = minutes = remaining = 0
    for w in course["weeks"]:
        sessions = []
        for s in w["sessions"]:
            total += 1
            m = int(s.get("minutes") or 0)
            minutes += m
            is_done = s["slug"] in done
            if is_done:
                done_n += 1
            else:
                remaining += m
            sessions.append(
                {
                    "slug": s["slug"],
                    "title": s["title"],
                    "day": s.get("day"),
                    "minutes": s.get("minutes", 75),
                    "type": s.get("type", "build"),
                    "objective": s.get("objective", ""),
                    "draft": bool(s.get("draft")),
                    "done": is_done,
                }
            )
        weeks.append(
            {
                "slug": w["slug"],
                "title": w["title"],
                "subtitle": w.get("subtitle", ""),
                "outcome": w.get("outcome", ""),
                "sessions": sessions,
            }
        )
    return {
        "slug": course["slug"],
        "title": course["title"],
        "tagline": course["tagline"],
        "description": course["description"],
        "accent": course["accent"],
        "language": course["language"],
        "status": course["status"],
        "focus": course.get("focus", []),
        "group": course.get("group", "Core"),
        "order": course.get("order", 1000),
        "track": course.get("track", ""),
        "variant": course.get("variant", ""),
        "level": course.get("level", ""),
        "prerequisites": course.get("prerequisites", []),
        "hours": course.get("hours"),
        "outcome": course.get("outcome", ""),
        "capstone": course.get("capstone", ""),
        "weeks": weeks,
        "totals": {
            "sessions": total,
            "done": done_n,
            "minutes": minutes,
            "remaining_minutes": remaining,
        },
    }


def _due_total(courses: list[dict[str, Any]]) -> int:
    due_total = 0
    now = datetime.now(UTC)
    for c in courses:
        cards = content.deck(c["slug"])
        if not cards:
            continue
        states = db.card_states(c["slug"])
        due_total += sum(
            1
            for card in cards
            if card["id"] not in states or datetime.fromisoformat(states[card["id"]]["due"]) <= now
        )
    return due_total


def _bootstrap() -> dict[str, Any]:
    done_map = db.progress_map()
    courses = []
    for c in content.load_courses():
        done = set(done_map.get(c["slug"], []))
        outline = _outline(c, done)
        data = assessments.load(c["slug"], c.get("dir"))
        outline["assessments"] = assessments.summaries(
            data, c, done, db.quiz_attempts(c["slug"])
        )
        courses.append(outline)
    return {
        "courses": courses,
        "streak": db.streak(),
        "activity": db.activity(200),
        "due": _due_total(courses),
        "drills": db.drill_stats(),
        "roadmaps": db.roadmaps(),
        "tracks": content.tracks(),
    }


def _course_or_404(slug: str) -> dict[str, Any]:
    course = content.find_course(slug)
    if not course:
        raise HTTPException(404, "no such course")
    return course


# ------------------------------------------------------------------------ api
@app.get("/api/bootstrap")
def bootstrap() -> JSONResponse:
    return JSONResponse(_bootstrap())


@app.get("/api/session/{course_slug}/{session_slug}")
def session(course_slug: str, session_slug: str) -> JSONResponse:
    course = _course_or_404(course_slug)
    sess = content.find_session(course, session_slug)
    if not sess:
        raise HTTPException(404, "no such session")

    flat = content.flat_sessions(course)
    idx = next(i for i, s in enumerate(flat) if s["slug"] == session_slug)
    prev_s = flat[idx - 1] if idx > 0 else None
    next_s = flat[idx + 1] if idx + 1 < len(flat) else None

    week_drills = content.drills(course_slug).get(str(sess.get("cold_open")), [])
    notes = db.session_notes(course_slug, session_slug)
    primary = db.primary_session_note(course_slug, session_slug)
    checks = assessments.checks_for(
        assessments.load(course_slug, course.get("dir")), session_slug
    )

    return JSONResponse(
        {
            "course": {
                "slug": course["slug"],
                "title": course["title"],
                "accent": course["accent"],
            },
            "session": {
                "slug": sess["slug"],
                "title": sess["title"],
                "day": sess.get("day"),
                "minutes": sess.get("minutes", 75),
                "type": sess.get("type", "build"),
                "objective": sess.get("objective", ""),
                "week": sess["week"],
                "week_title": sess["week_title"],
                "done_when": sess.get("done_when", []),
                "sources": sess.get("sources", []),
                "draft": bool(sess.get("draft")),
                "done": db.is_done(course_slug, session_slug),
            },
            "videos": sess.get("videos", []),
            "checks": [
                {
                    "id": c["id"],
                    "after": c["after"],
                    "title": c["title"],
                    "questions": len(c["questions"]),
                }
                for c in checks
            ],
            "html": render.render(sess["body"]),
            "toc": render.toc(sess["body"]),
            "drills": week_drills,
            "note": primary,
            "notes": [n for n in notes if not primary or n["id"] != primary["id"]],
            "notes_count": len(notes),
            "prev": prev_s and {"slug": prev_s["slug"], "title": prev_s["title"]},
            "next": next_s and {"slug": next_s["slug"], "title": next_s["title"]},
        }
    )


@app.post("/api/progress")
def set_progress(body: ProgressIn) -> JSONResponse:
    course = _course_or_404(body.course)
    if not content.find_session(course, body.session):
        raise HTTPException(404, "no such session")
    db.set_progress(body.course, body.session, body.done)
    return JSONResponse({"ok": True, "done": body.done})


# ---------------------------------------------------------------------- notes
@app.get("/api/notes")
def notes_list(
    q: str = "",
    tag: str = "",
    kind: str = "",
    course: str = "",
    session: str = "",
    pinned: bool | None = Query(default=None),
) -> JSONResponse:
    return JSONResponse(
        {
            "notes": db.list_notes(
                q=q, tag=tag, kind=kind, course=course, session=session, pinned=pinned
            )
        }
    )


@app.get("/api/notes/tags")
def notes_tags() -> JSONResponse:
    return JSONResponse({"tags": db.tags()})


@app.get("/api/notes/export")
def notes_export() -> PlainTextResponse:
    return PlainTextResponse(
        db.export_notes_md(),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="notes.md"'},
    )


@app.post("/api/notes")
def notes_create(body: NoteCreate) -> JSONResponse:
    return JSONResponse(
        db.create_note(
            title=body.title,
            body=body.body,
            kind=body.kind,
            course=body.course,
            session=body.session,
            tags=body.tags,
            pinned=body.pinned,
        )
    )


@app.post("/api/notes/daily")
def notes_daily() -> JSONResponse:
    return JSONResponse(db.daily_note())


@app.get("/api/notes/{note_id}")
def notes_get(note_id: int) -> JSONResponse:
    note = db.get_note(note_id)
    if not note:
        raise HTTPException(404, "no such note")
    return JSONResponse(note)


@app.patch("/api/notes/{note_id}")
def notes_patch(note_id: int, body: NotePatch) -> JSONResponse:
    note = db.update_note(note_id, **body.model_dump(exclude_none=True))
    if not note:
        raise HTTPException(404, "no such note")
    return JSONResponse(note)


@app.delete("/api/notes/{note_id}")
def notes_delete(note_id: int) -> JSONResponse:
    if not db.delete_note(note_id):
        raise HTTPException(404, "no such note")
    return JSONResponse({"ok": True})


@app.post("/api/render")
def render_body(body: RenderIn) -> JSONResponse:
    return JSONResponse({"html": render.render_safe(body.body)})


# -------------------------------------------------------------------- drills
@app.post("/api/drill")
def drill(body: DrillIn) -> JSONResponse:
    db.save_drill(body.drill_id, body.correct)
    return JSONResponse({"ok": True})


# ---------------------------------------------------------------- flashcards
@app.get("/api/deck/{course_slug}")
def get_deck(course_slug: str) -> JSONResponse:
    _course_or_404(course_slug)
    now = datetime.now(UTC)
    states = db.card_states(course_slug)
    cards = []
    for card in content.deck(course_slug):
        st = states.get(card["id"])
        due = True
        if st:
            due = datetime.fromisoformat(st["due"]) <= now
        cards.append(
            {
                **card,
                "due": due,
                "reps": st["reps"] if st else 0,
                "interval": st["interval_days"] if st else 0,
            }
        )
    due_n = sum(1 for c in cards if c["due"])
    return JSONResponse({"cards": cards, "due": due_n, "total": len(cards)})


@app.post("/api/review")
def review(body: ReviewIn) -> JSONResponse:
    return JSONResponse(db.grade_card(body.course, body.card_id, body.grade))


# ------------------------------------------------------------------- roadmaps
@app.get("/api/roadmaps")
def roadmaps_list() -> JSONResponse:
    return JSONResponse({"roadmaps": db.roadmaps()})


@app.get("/api/roadmaps/export")
def roadmaps_export() -> PlainTextResponse:
    text = yaml.safe_dump(db.roadmaps_yaml_data(), sort_keys=False, allow_unicode=True, width=100)
    return PlainTextResponse(
        text,
        media_type="application/x-yaml; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="roadmaps.yaml"'},
    )


@app.post("/api/roadmaps")
def roadmaps_create(body: RoadmapIn) -> JSONResponse:
    return JSONResponse(db.create_roadmap(body.title, body.subtitle, body.accent))


@app.get("/api/roadmaps/{roadmap_id}")
def roadmaps_get(roadmap_id: int) -> JSONResponse:
    rm = db.roadmap(roadmap_id)
    if not rm:
        raise HTTPException(404, "no such roadmap")
    return JSONResponse(rm)


@app.patch("/api/roadmaps/{roadmap_id}")
def roadmaps_patch(roadmap_id: int, body: RoadmapPatch) -> JSONResponse:
    rm = db.update_roadmap(roadmap_id, **body.model_dump(exclude_none=True))
    if not rm:
        raise HTTPException(404, "no such roadmap")
    return JSONResponse(rm)


@app.delete("/api/roadmaps/{roadmap_id}")
def roadmaps_delete(roadmap_id: int) -> JSONResponse:
    if not db.delete_roadmap(roadmap_id):
        raise HTTPException(404, "no such roadmap")
    return JSONResponse({"ok": True})


@app.post("/api/roadmaps/{roadmap_id}/milestones")
def milestones_create(roadmap_id: int, body: MilestoneIn) -> JSONResponse:
    if not db.roadmap(roadmap_id):
        raise HTTPException(404, "no such roadmap")
    m = db.create_milestone(roadmap_id, body.title, body.note)
    return JSONResponse(m or {})


@app.patch("/api/milestones/{milestone_id}")
def milestones_patch(milestone_id: int, body: MilestonePatch) -> JSONResponse:
    m = db.update_milestone(milestone_id, **body.model_dump(exclude_none=True))
    if not m:
        raise HTTPException(404, "no such milestone")
    return JSONResponse(m)


@app.delete("/api/milestones/{milestone_id}")
def milestones_delete(milestone_id: int) -> JSONResponse:
    if not db.delete_milestone(milestone_id):
        raise HTTPException(404, "no such milestone")
    return JSONResponse({"ok": True})


@app.post("/api/milestones/{milestone_id}/nodes")
def nodes_create(milestone_id: int, body: NodeIn) -> JSONResponse:
    n = db.create_node(milestone_id, body.title, body.url, body.note, body.course, body.session)
    if not n:
        raise HTTPException(404, "no such milestone")
    return JSONResponse(n)


@app.patch("/api/nodes/{node_id}")
def nodes_patch(node_id: int, body: NodePatch) -> JSONResponse:
    n = db.update_node(node_id, **body.model_dump(exclude_none=True))
    if not n:
        raise HTTPException(404, "no such node")
    return JSONResponse(n)


@app.delete("/api/nodes/{node_id}")
def nodes_delete(node_id: int) -> JSONResponse:
    if not db.delete_node(node_id):
        raise HTTPException(404, "no such node")
    return JSONResponse({"ok": True})


# -------------------------------------------------------------------- media
@app.get("/media/{course_slug}/{name}")
@app.head("/media/{course_slug}/{name}")
def media(course_slug: str, name: str) -> FileResponse:
    course = _course_or_404(course_slug)
    if Path(name).name != name or ".." in Path(name).parts:
        raise HTTPException(404, "no such media")
    ext = Path(name).suffix.lower()
    if ext not in MEDIA_TYPES:
        raise HTTPException(404, "no such media")
    root = (content.CONTENT_DIR / course.get("dir", course["slug"]) / "media").resolve()
    path = (root / name).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        raise HTTPException(404, "no such media") from None
    if not path.is_file():
        raise HTTPException(404, "no such media")
    return FileResponse(
        path,
        media_type=MEDIA_TYPES[ext],
        headers={"Cache-Control": "private, max-age=3600"},
    )


# --------------------------------------------------------------- assessments
def _assessment_data(course: dict[str, Any]) -> dict[str, Any]:
    return assessments.load(course["slug"], course.get("dir"))


def _assessment_summary(course: dict[str, Any], aid: str) -> dict[str, Any] | None:
    done = set(db.progress_map().get(course["slug"], []))
    rows = db.quiz_attempts(course["slug"])
    return next(
        (
            s
            for s in assessments.summaries(_assessment_data(course), course, done, rows)
            if s["id"] == aid
        ),
        None,
    )


def _deadline(attempt: dict[str, Any], assessment: dict[str, Any]) -> datetime:
    started = datetime.fromisoformat(attempt["started_at"])
    return started + timedelta(minutes=assessment["minutes"])


def _late(attempt: dict[str, Any], assessment: dict[str, Any]) -> bool:
    # A 60-second grace on submit covers a slow final click, not a longer run.
    return datetime.now().astimezone() > _deadline(attempt, assessment) + timedelta(seconds=60)


def _grade_response(
    assessment: dict[str, Any], answers: dict[str, Any], attempt_id: int | None, late: bool
) -> dict[str, Any]:
    results = assessments.grade(assessment, answers)
    score, maximum = assessments.score(results)
    passed = maximum > 0 and (score / maximum) >= assessment["pass"] and not late
    return {
        "attempt_id": attempt_id,
        "score": score,
        "max_score": maximum,
        "pct": round((score / maximum) * 100) if maximum else 0,
        "pass": assessment["pass"],
        "passed": passed,
        "late": late,
        "results": results,
    }


@app.get("/api/assessments/{course_slug}")
def assessments_list(course_slug: str) -> JSONResponse:
    course = _course_or_404(course_slug)
    data = _assessment_data(course)
    done = set(db.progress_map().get(course["slug"], []))
    return JSONResponse(
        {
            "assessments": assessments.summaries(
                data, course, done, db.quiz_attempts(course["slug"])
            ),
            "checks": [
                {"id": c["id"], "session": c["session"], "title": c["title"]}
                for c in data["checks"]
            ],
        }
    )


@app.get("/api/assessments/{course_slug}/{aid}")
def assessment_get(course_slug: str, aid: str) -> JSONResponse:
    course = _course_or_404(course_slug)
    data = _assessment_data(course)
    assessment = assessments.find(data, aid)
    if not assessment:
        raise HTTPException(404, "no such assessment")
    summary = None
    open_attempt = None
    if assessment["kind"] != "check":
        summary = _assessment_summary(course, aid)
        attempt = db.open_quiz_attempt(course["slug"], aid)
        if attempt:
            open_attempt = {
                "id": attempt["id"],
                "started_at": attempt["started_at"],
                "deadline": _deadline(attempt, assessment).isoformat(),
            }
    return JSONResponse(
        {
            "assessment": assessments.public(assessment),
            "state": summary,
            "open_attempt": open_attempt,
        }
    )


@app.post("/api/assessments/{course_slug}/{aid}/start")
def assessment_start(
    course_slug: str, aid: str, body: AttemptStartIn | None = None
) -> JSONResponse:
    course = _course_or_404(course_slug)
    data = _assessment_data(course)
    assessment = assessments.find(data, aid)
    if not assessment:
        raise HTTPException(404, "no such assessment")
    questions = [assessments.public_question(q) for q in assessment["questions"]]
    if assessment["kind"] == "check":
        return JSONResponse(
            {
                "attempt_id": None,
                "started_at": None,
                "deadline": None,
                "resumed": False,
                "practice": False,
                "assessment": assessments.public(assessment, with_questions=False),
                "questions": questions,
            }
        )

    summary = _assessment_summary(course, aid)
    if not summary or not summary["unlocked"]:
        raise HTTPException(409, (summary or {}).get("reason") or "assessment locked")

    if body is not None and body.practice:
        started = datetime.now().astimezone()
        deadline = started + timedelta(minutes=assessment["minutes"])
        return JSONResponse(
            {
                "attempt_id": None,
                "started_at": started.isoformat(),
                "deadline": deadline.isoformat(),
                "resumed": False,
                "practice": True,
                "assessment": assessments.public(assessment, with_questions=False),
                "questions": questions,
            }
        )

    attempt = db.open_quiz_attempt(course["slug"], aid)
    if attempt:
        deadline = _deadline(attempt, assessment)
        if datetime.now().astimezone() <= deadline + timedelta(seconds=60):
            return JSONResponse(
                {
                    "attempt_id": attempt["id"],
                    "started_at": attempt["started_at"],
                    "deadline": deadline.isoformat(),
                    "resumed": True,
                    "practice": False,
                    "assessment": assessments.public(assessment, with_questions=False),
                    "questions": questions,
                }
            )
        db.finish_quiz_attempt(
            attempt["id"],
            0,
            assessments.max_score(assessment),
            False,
            attempt["answers"],
            {"late": True, "auto": True, "results": []},
        )

    if summary["attempts_used"] >= assessment["attempts"]:
        raise HTTPException(409, "attempt limit reached")
    created = db.create_quiz_attempt(
        course["slug"], aid, assessment["kind"], assessments.max_score(assessment)
    )
    deadline = _deadline(created, assessment)
    return JSONResponse(
        {
            "attempt_id": created["id"],
            "started_at": created["started_at"],
            "deadline": deadline.isoformat(),
            "resumed": False,
            "practice": False,
            "assessment": assessments.public(assessment, with_questions=False),
            "questions": questions,
        }
    )


@app.post("/api/assessments/{course_slug}/{aid}/submit")
def assessment_submit(course_slug: str, aid: str, body: QuizSubmitIn) -> JSONResponse:
    course = _course_or_404(course_slug)
    assessment = assessments.find(_assessment_data(course), aid)
    if not assessment:
        raise HTTPException(404, "no such assessment")
    if assessment["kind"] == "check":
        return JSONResponse(_grade_response(assessment, body.answers, None, False))

    if body.practice:
        graded = _grade_response(assessment, body.answers, None, False)
        graded["practice"] = True
        graded["recorded"] = False
        return JSONResponse(graded)

    if body.attempt_id is None:
        raise HTTPException(400, "attempt_id required")
    attempt = db.get_quiz_attempt(body.attempt_id)
    if (
        not attempt
        or attempt["course"] != course["slug"]
        or attempt["assessment"] != aid
    ):
        raise HTTPException(404, "no such attempt")
    if attempt["finished_at"]:
        raise HTTPException(409, "attempt already submitted")
    late = _late(attempt, assessment)
    graded = _grade_response(assessment, body.answers, attempt["id"], late)
    db.finish_quiz_attempt(
        attempt["id"],
        graded["score"],
        graded["max_score"],
        graded["passed"],
        body.answers,
        {"late": late, "results": graded["results"]},
    )
    graded["practice"] = False
    graded["recorded"] = True
    return JSONResponse(graded)


@app.get("/api/assessments/{course_slug}/{aid}/attempts")
def assessment_attempts(course_slug: str, aid: str) -> JSONResponse:
    course = _course_or_404(course_slug)
    rows = db.quiz_attempts(course["slug"], aid)
    return JSONResponse(
        {
            "attempts": [
                {
                    "id": r["id"],
                    "started_at": r["started_at"],
                    "finished_at": r["finished_at"],
                    "score": r["score"],
                    "max_score": r["max_score"],
                    "pct": round((r["score"] / r["max_score"]) * 100) if r["max_score"] else 0,
                    "passed": r["passed"],
                    "late": bool(r["detail"].get("late")),
                    "results": r["detail"].get("results", []),
                    "open": r["finished_at"] is None,
                }
                for r in rows
            ]
        }
    )


# ------------------------------------------------------------------ problems
def _problem_or_404(pid: str) -> dict[str, Any]:
    problem = problems.find(pid)
    if not problem:
        raise HTTPException(404, "no such problem")
    return problem


def _judge_cases(problem: dict[str, Any], hidden: bool) -> list[dict[str, Any]]:
    return [c for c in problem["cases"] if hidden or not c["hidden"]]


def _problem_results(
    problem: dict[str, Any], result: dict[str, Any]
) -> list[dict[str, Any]]:
    by_name = {c["name"]: c for c in problem["cases"]}
    reveal_hidden = bool(result.get("passed"))
    out = []
    for row in result.get("results", []):
        case = by_name.get(row.get("name"))
        item: dict[str, Any] = {
            "name": row.get("name"),
            "passed": bool(row.get("passed")),
            "hidden": bool(case and case["hidden"]),
        }
        if row.get("error"):
            item["error"] = row["error"]
        if case and (not case["hidden"] or reveal_hidden):
            item["case"] = problems.public_case(case)
        out.append(item)
    return out


@app.get("/api/judge")
def judge_status() -> JSONResponse:
    return JSONResponse(judge.available())


@app.get("/api/problems")
def problems_list(course: str = "", session: str = "") -> JSONResponse:
    solved: set[str] = set()
    if course:
        _course_or_404(course)
        solved = db.problem_solved(course)
    rows = []
    for problem in problems.load_all():
        if course and problem["course"] != course:
            continue
        if session and problem["session"] != session:
            continue
        if not course:
            solved = solved | db.problem_solved(problem["course"])
        rows.append(problems.summary(problem, problem["id"] in solved))
    return JSONResponse({"problems": rows})


@app.get("/api/problems/{pid}")
def problem_get(pid: str) -> JSONResponse:
    problem = _problem_or_404(pid)
    solved = pid in db.problem_solved(problem["course"])
    return JSONResponse(
        {"problem": problems.public(problem, solved), "judge": judge.available()}
    )


@app.post("/api/problems/{pid}/run")
def problem_run(pid: str, body: CodeIn) -> JSONResponse:
    problem = _problem_or_404(pid)
    result = judge.run(problem, body.code, _judge_cases(problem, hidden=False))
    if result["status"] == "busy":
        raise HTTPException(429, result["error"])
    return JSONResponse(
        {
            "status": result["status"],
            "passed": result["passed"],
            "results": _problem_results(problem, result),
            "runtime_ms": result["runtime_ms"],
            "error": result.get("error", ""),
            "stdout": result.get("stdout", ""),
            "stderr": result.get("stderr", ""),
            "sandbox": result.get("sandbox"),
        }
    )


@app.post("/api/problems/{pid}/submit")
def problem_submit(pid: str, body: CodeIn) -> JSONResponse:
    problem = _problem_or_404(pid)
    result = judge.run(problem, body.code, _judge_cases(problem, hidden=True))
    if result["status"] == "busy":
        raise HTTPException(429, result["error"])
    db.save_problem_attempt(
        problem["course"],
        problem["id"],
        body.code,
        result["status"],
        result["passed"],
        result["runtime_ms"],
        {
            "status": result["status"],
            "results": [
                {
                    "name": r.get("name"),
                    "passed": bool(r.get("passed")),
                    "error": r.get("error", ""),
                }
                for r in result.get("results", [])
            ],
            "sandbox": result.get("sandbox"),
        },
    )
    return JSONResponse(
        {
            "status": result["status"],
            "passed": result["passed"],
            "results": _problem_results(problem, result),
            "runtime_ms": result["runtime_ms"],
            "error": result.get("error", ""),
            "stdout": result.get("stdout", ""),
            "stderr": result.get("stderr", ""),
            "sandbox": result.get("sandbox"),
        }
    )


@app.post("/api/problems/{pid}/solution")
def problem_solution(pid: str, body: SolutionIn) -> JSONResponse:
    problem = _problem_or_404(pid)
    solved = pid in db.problem_solved(problem["course"])
    if not solved and not body.confirm:
        raise HTTPException(400, "confirmation required")
    return JSONResponse({"solution": problem["solution"], "solved": solved})


@app.get("/api/problems/{pid}/attempts")
def problem_attempts(pid: str) -> JSONResponse:
    problem = _problem_or_404(pid)
    rows = db.problem_attempts(problem["course"], pid)
    return JSONResponse({"attempts": rows})


@app.delete("/api/problem-attempts/{attempt_id}")
def problem_attempt_delete(attempt_id: int) -> JSONResponse:
    if not db.delete_problem_attempt(attempt_id):
        raise HTTPException(404, "no such attempt")
    return JSONResponse({"ok": True})


# --------------------------------------------------------------------- admin
@app.get("/api/export")
def export() -> JSONResponse:
    return JSONResponse(db.export_all())


@app.post("/api/reset")
def reset() -> JSONResponse:
    db.reset()
    return JSONResponse({"ok": True})


@app.get("/api/theme.css")
def theme_css() -> PlainTextResponse:
    return PlainTextResponse(render.PYGMENTS_CSS, media_type="text/css")


@app.get("/favicon.svg")
def favicon() -> FileResponse:
    return FileResponse(WEB / "favicon.svg")


app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
