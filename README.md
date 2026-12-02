# The Loop

A private, localhost-only training ground for rebuilding programming fluency.
One session at a time: cold recall, one idea, one runnable build, then commit.

No account. No cloud. No telemetry. No outbound requests. It runs on your
machine, from plain files, and your data is a SQLite database you can copy.

```bash
uv sync
uv run python serve.py --open
```

→ http://127.0.0.1:8420

> The server binds `127.0.0.1` only. It is designed for one person on one
> machine. Do not expose it to a network.

---

## What it is

- **The Loop** — a daily ritual: cold-open retrieval → one idea → build from a
  spec → explain → commit. Every session has a visible finish.
- **The Ladder** — a set of courses ordered from fluency to systems,
  networking, and security. Add your own under `content/`.
- **The Map** — editable roadmaps with milestones and nodes, because real goals
  rarely fit one linear curriculum.

The pedagogy is the product: retrieval before content, interleaved review,
generation from a blank file, immediate feedback, and spaced re-tests.

---

## What is here

| Piece | What it does |
|---|---|
| `app/` | FastAPI + SQLite backend: content loader, progress, notes, flashcards, roadmaps, assessments, coding judge |
| `web/` | the whole SPA: one HTML shell, one CSS file, one JS file, no build step |
| `content/` | thirty-six courses, 664 sessions; a quick entry point and a deep path for every track |
| `content/python-reboot/` | 24 prose sessions, 3 local videos, 30 inline checks, 4 module tests, a final exam, 8 coding problems |
| `tools/` | QA, curriculum validation, media validation, source-link checking, roadmap import |
| `AUTHORING.md` | how to write a session, video, assessment, or problem |
| `serve.py` | starts the local server on `127.0.0.1:8420` |

Sessions without a `.md` file still render: the app synthesises a syllabus page
from `course.yaml` and marks it **draft**. The build task and done-when criteria
are complete from day one, so a course can ship before every lesson is prose.

---

## The courses

Thirty-six courses in eighteen tracks: **quick** (orientation, one working
artifact) or **deep** (capability, a project ladder, and a capstone).
`content/tracks.yaml` declares one of each per track and names any course that is
still missing, so a gap is visible instead of implied. The Tracks page shows the
pairs side by side. `tools/qa_curriculum.py` is the gate.

| # | Course | Slug | Variant | Sessions | State |
|---|---|---|---|---|---|
| 1 | CS Quick | `cs-quick` | quick | 10 | prose + checks + final |
| 2 | CS Deep | `cs-deep` | deep | 32 | syllabus + 4 tests + final + capstone |
| 3 | Python Quick | `python-quick` | quick | 10 | prose + checks + final |
| 4 | Python Reboot | `python-reboot` | deep | 24 | prose + 4 tests + final + capstone |
| 5 | Networking Quick | `networking-quick` | quick | 8 | prose + checks + final |
| 6 | Networking, Actually | `networking` | deep | 24 | prose + 2 tests + final + capstone |
| 7 | C Quick | `c-quick` | quick | 10 | prose + checks + final |
| 8 | C for Systems & Security | `c-systems` | deep | 24 | syllabus + 2 prose + 3 tests + final + capstone |
| 9 | Linux Admin Deep | `linux-admin-deep` | deep | 30 | prose + 3 tests + final + capstone |
| 10 | Linux Admin Quick | `linux-admin-quick` | quick | 10 | prose + checks + final |
| 11 | Security Core | `cyber-core` | deep | 24 | prose + 2 tests + final + capstone |
| 12 | Security Quick | `security-quick` | quick | 10 | prose + checks + final |
| 13 | Red Team Path | `cyber-red` | deep | 28 | syllabus + 2 prose + 4 tests + final + capstone |
| 14 | Blue Team / DFIR Path | `cyber-blue` | deep | 28 | syllabus + 2 prose + 4 tests + final + capstone |
| 15 | Exploit Development | `cyber-exploit` | deep | 28 | syllabus + 2 prose + 4 tests + final + capstone |
| 16 | Embedded / IoT Security | `cyber-embedded` | deep | 24 | syllabus + 2 prose + 3 tests + final + capstone |
| 17 | AppSec / Web | `cyber-appsec` | deep | 28 | syllabus + 2 prose + 4 tests + final + capstone |
| 18 | Software Engineering Deep | `swe-deep` | deep | 40 | prose + 4 tests + final + capstone |
| 19 | Software Engineering Quick | `swe-quick` | quick | 12 | prose + checks + final |
| 20 | Red Quick | `red-quick` | quick | 10 | prose + checks + final |
| 21 | Blue Team Quick | `blue-quick` | quick | 10 | prose + checks + final |
| 22 | AppSec Quick | `appsec-quick` | quick | 10 | prose + checks + final |
| 23 | Exploit Quick | `exploit-quick` | quick | 10 | prose + checks + final |
| 24 | Malware Analysis Quick | `malware-quick` | quick | 10 | prose + checks + final |
| 25 | Network Security Quick | `netsec-quick` | quick | 10 | prose + checks + final |
| 26 | Cloud Security Quick | `cloudsec-quick` | quick | 10 | prose + checks + final |
| 27 | GRC Quick | `grc-quick` | quick | 8 | prose + checks + final |
| 28 | Malware Analysis Deep | `malware-deep` | deep | 28 | syllabus + 4 tests + final + capstone |
| 29 | Network Security Deep | `netsec-deep` | deep | 24 | syllabus + 4 tests + final + capstone |
| 30 | Cloud Security Deep | `cloudsec-deep` | deep | 24 | syllabus + 4 tests + final + capstone |
| 31 | GRC Deep | `grc-deep` | deep | 20 | syllabus + 3 tests + final + capstone |
| 32 | IoT Security Quick | `iotsec-quick` | quick | 8 | prose + checks + final |
| 33 | Embedded Quick | `embedded-quick` | quick | 10 | prose + checks + final |
| 34 | Embedded Deep | `embedded-deep` | deep | 28 | syllabus + 4 tests + final + capstone |
| 35 | Linux Embedded Quick | `linux-embedded-quick` | quick | 10 | prose + checks + final |
| 36 | Linux Embedded Deep | `linux-embedded-deep` | deep | 30 | syllabus + 4 tests + final + capstone |

The courses are a starting point. The app reads whatever is under `content/`;

Two deliberate deviations are recorded rather than hidden:

- `grc-deep` is 20 sessions. It is a management track with no coding project
  ladder, so it sits below the generic 24–40 deep-course range; the syllabus,
  three module tests, final, and capstone are complete.
- Deep courses marked `next` or `later` ship as syllabus-first: every session has
  an objective, a runnable build, checkable done-when criteria, and sources, and
  the course has module tests, a final, and a capstone. Their prose pages land
  session by session. Every `active` deep course has full prose and inline
  checks. The three Python Reboot videos are explicitly labelled pilots: silent
  text cards, captions and transcripts included, with narrated replacements
  planned.
delete what you do not want, or add your own.

---

## How to use it

- **Home** — continue card, streak, courses, roadmaps.
- **Tracks** — every track grouped by school, with the quick and deep course
  side by side. A missing course is shown as a gap, not hidden.
- **Course** — weeks, sessions, progress, assessments, problem link.
- **Session** — cold open, optional local video (captions + transcript), lesson,
  inline section checks, build task, done-when checklist, notes, focus timer,
  sources.
- **Search** — `⌘K` finds courses and sessions from one palette.
- **Notes** — searchable markdown notes; session notes, daily journal, scratch
  notes; `⌘J` quick capture; export as one markdown file.
- **Flashcards** — due queue with a simple SM-2-style scheduler.
- **Roadmaps** — create, reorder, toggle, export YAML.
- **Assessments** — a module test unlocks when its week is done; the final exam
  unlocks when every session is done and every test is passed. Grading, the
  time limit, and the retake cap are enforced on the server. After the
  recorded attempts are used, an unrecorded practice run is available.
- **Problems** — small Python exercises with visible and hidden cases. `Run`
  checks the visible examples; `Submit` runs the hidden suite. Code stays local.
- **Stats** — 26-week heatmap, per-course bars, drill accuracy.
- **Settings** — privacy statement, JSON/notes export, reset.

Keyboard: `⌘K` palette · `⌘J` quick note · `j`/`k` next/previous session ·
`c` complete · `space` reveal a drill or flip a card · `1–4` grade a card ·
`⌘S` save a note.

---

## Adding content

Create `content/<slug>/course.yaml`:

```yaml
slug: my-course
title: My Course
tagline: One line
description: >
  What it is for, in plain language.
accent: "#ffc45c"
language: python
status: active          # active | next | later
group: Core            # Core | Systems | Security | Tooling
order: 11
focus: [topic, topic]
weeks:
  - slug: week-1
    title: First week
    subtitle: what changes
    outcome: One checkable sentence.
    sessions:
      - slug: 01-first
        title: The first session
        day: 1
        minutes: 75
        type: build
        objective: One verb-first sentence.
        build: A runnable artifact, in two sentences.
        done_when: [criterion, criterion]
        sources:
          - {title: "Official docs", url: "https://…", kind: primary}
          - {title: "Practice set", url: "https://…", kind: practice}
```

Then add `week-1/01-first.md` with frontmatter and prose. The `.md` overrides the
YAML entry. Optionally add `drills.json`, `deck.json`, `assessments.json`,
`problems/*.yaml`, and `media/`.

See `AUTHORING.md` for the full procedure, including videos, assessments, and
coding problems.

---

## Data and backup

Everything lives in `data/loop.db` (directory `0700`, file `0600`). To back up,
stop the server and copy the file:

```bash
cp data/loop.db ~/loop-backup-$(date +%F).db
```

`rm -rf data/` starts over: the schema is recreated and the seeded roadmap
appears again. Notes and progress are deleted; course files are untouched.

Exports: `Settings → Download JSON` (everything) or `Download notes .md`
(readable markdown, one section per note).

---

## Privacy and safety

- Binds `127.0.0.1` only. Never `0.0.0.0`.
- No CDNs, no web fonts, no analytics, no crash reporting, no update checks.
- No accounts, no cookies, no server sessions. Single user by construction.
- Content is plain markdown on disk. If the app dies, the material is readable.
- The only network requests the app makes are to itself. External source links
  open in a new tab when you click them; the page never fetches them.
- Destructive actions require explicit confirmation.
- Videos are local files. There is no embed, iframe, remote poster, or autoplay.
- Answer keys and hidden test cases stay on the server and are not included in a
  pre-submission response.
- User code never runs inside the FastAPI process. The judge runs a fresh
  subprocess with an empty network namespace, rlimits, a capped output stream,
  and a per-case timeout. If network isolation is unavailable it refuses to run.

### The judge is not a hostile-code sandbox

It is a local single-user convenience. On Linux it prefers `bwrap` for a
read-only system and one writable work directory; otherwise it uses
`unshare -Urn` for network isolation only. Do not use it to run code from other
people. If you ever accept untrusted submissions, replace it with a VM,
container, or dedicated sandbox service.

The judge is Python-only in this version.

---

## Development

```bash
uv sync
uv run python serve.py --reload          # dev server on :8420
uv run ruff check app/ tools/            # lint
uv run ruff format app/ tools/           # format
uv run python tools/qa.py --base http://127.0.0.1:8420
uv run python tools/qa_learning.py       # assessments, problems, judge
uv run python tools/qa_curriculum.py     # tracks, variants, roadmaps, sessions
uv run python tools/check_media.py       # local video metadata
uv run python tools/check_sources.py --list
```

`tools/qa.py` walks every course and session the bootstrap advertises and checks
that each one resolves, renders, carries an objective, done-when criteria, and
at least two sources; it also checks media responses and public payloads.
`tools/qa_learning.py` validates the assessment bank, locking logic, hidden-case
split, and runs every reference solution through the real sandbox.
`tools/qa_curriculum.py` checks the two-tier model: declared tracks and variants,
course counts, session contracts, capstones, roadmap resolution, and duplicate
IDs. Shipped (`status: active`) courses must meet the full contract; planned
courses report the same gaps as warnings.
`tools/check_media.py` checks duration, captions, transcripts, posters, metadata,
and size. `tools/check_sources.py` checks source URLs for link rot.

---

## Requirements

- Linux, Python 3.12+, [`uv`](https://docs.astral.sh/uv/).
- Optional: `bwrap` or `unshare` for the coding judge; `ffmpeg`/`ffprobe` for
  authoring or checking videos.
- No Node, no accounts, no browser extensions.

---

## License

MIT. See `LICENSE`.
