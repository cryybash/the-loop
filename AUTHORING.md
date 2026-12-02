# AUTHORING — how to write a session

The content rule, from `PLAN.md` §10:

> **Two sources minimum per session: one primary/official, one practice.**
> If a claim can't be traced to a source, it doesn't go in the lesson.

A session is a contract, not a blog post. The contract is: **objective** (what the
learner can do afterwards), **build** (a runnable artifact), **done when**
(criteria a stranger could check). Prose exists to make the build possible and to
name the failure modes.

Read `LEARNER.md` before writing. Do not explain syntax the learner already knows.
Spend the words on *why* and on the specific trap. Write like a senior colleague
pairing with them, not like a tutorial narrator.

---

## The 8-step procedure

1. **Pick one concept.** One session, one idea. If the title needs an "and", it is
   probably two sessions.
2. **Find the primary source.** Official docs, an RFC, a standard, or a canonical
   book. This is what the lesson is allowed to assert.
3. **Find one practice source.** A lab, an exercise set, a CTF, a worked problem
   set. The learner must do something with the idea, not just read it.
4. **Write the build task so it forces the concept.** Not a tour of the feature: a
   small artifact that cannot be completed without the idea. It must run.
5. **Write 2–3 done-when criteria a stranger could check.** "Tests pass" is not
   enough; say which inputs and which outputs. Include a rejection case.
6. **Add 1–3 flashcards.** One fact or discrimination per card. Front is a
   question; back is the answer plus the reason.
7. **Add one drill for the week.** `predict`, `write`, or `fix`, with a short
   answer that explains the mechanism.
8. **Add `sources:` to the frontmatter.** One `primary`, one `practice`. Check the
   URLs with `tools/check_sources.py`.

Then write the prose in the conventional shape:

```
## Why this matters     — 2–3 sentences, the learner's actual work
## The idea             — one concept, prose + one code block (≤15 lines)
## Build                — numbered steps, runnable
## Stretch              — one harder variation
## Traps                — 2–3 [!WARNING] callouts, the specific mistake
```

Sections are conventional, not mandatory. `## Traps` exists because the same
mistakes recur; name them explicitly.

---

## Course metadata

`course.yaml` now carries the two-tier model. A course is either `quick`
(orientation, one project, a short final) or `deep` (a project ladder, module
tests, a capstone). `level` is `foundation`, `intermediate`, or `advanced`.
`prerequisites` are course slugs; a warning, not a gate.

```yaml
track: linux-admin          # must exist in content/tracks.yaml
variant: quick              # quick | deep
level: foundation
prerequisites: [networking-quick]
hours: 18
outcome: Provision a small host, run one service, and explain its logs.
capstone: 10-hardening      # deep courses must name a real artifact session
```

`content/tracks.yaml` declares one quick and one deep course per track. A course
that does not exist yet is listed under `missing` with a reason, so the gap is
visible. Remove the reason when the course ships. Run `tools/qa_curriculum.py`
after any course or roadmap change.

The same file drives the **Tracks** page (`#/tracks`): it groups tracks by
`school`, shows the quick and deep course side by side, and renders a missing
course as a dashed gap rather than hiding it. The search palette (`⌘K`) indexes
course titles as well as sessions, so a learner can jump to a course page
directly.

## File layout

Sessions are `NN-slug.md` where `NN` is the **global day number** within the
course. That makes slugs unique across weeks and keeps URLs stable.

```
content/python-reboot/
├── course.yaml
├── week-1/
│   ├── 01-core-data-model.md
│   └── 02-control-flow.md
├── week-2/…
├── drills.json          # {"1": [{"id","kind","q","a"}], …}
└── deck.json            # [{"id","front","back","tag"}, …]
```

A `.md` file overrides a YAML session with the same slug. A session declared only
in `course.yaml` renders as a **draft** syllabus page: objective, build, done-when,
and sources are shown, with a notice that prose lands later. Ship the syllabus
first; write prose session by session.

---

## Filled example

`content/python-reboot/week-1/01-core-data-model.md`:

```markdown
---
day: 1
title: The core data model
minutes: 75
type: build
objective: Predict the type, truthiness, and identity of any simple value before you run it.
cold_open: 1
done_when:
  - format_bytes(0) is "0 B", 999 is "999 B", 1500 is "1.5 kB", 1_500_000 is "1.5 MB"
  - parse_quantity("3.5kg") returns (3.5, "kg") and rejects "kg", "", and "3.5"
  - a 12-assert self-test at the bottom of the file prints OK
  - you can explain why 0.1 + 0.2 == 0.3 is False and what to use instead
sources:
  - title: Python docs — Data model
    url: https://docs.python.org/3/reference/datamodel.html
    kind: primary
  - title: Python docs — Built-in types
    url: https://docs.python.org/3/library/stdtypes.html
    kind: primary
  - title: Python Morsels — exercises
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

Almost every bug in a small tool is a prediction failure. You thought a value was
a number and it was a string; you thought two things were the same and only their
values matched. In log triage and security tooling that class of mistake is
expensive: a hash compared with `is`, a port parsed as text, an indicator that
"equals" but is not the same bytes.

## The idea

Types are contracts. `int` and `float` do arithmetic; `str` and `bytes` are
different worlds that never compare equal; `None` means absence and nothing else.

```python
print(bool(0), bool(""), bool([]))   # False False False
print(0 == 0.0, 0 is 0.0)            # True False
print(b"abc" == "abc")               # False
```

`==` asks "same value". `is` asks "same object". Use `is` for `None`, `True`,
`False`, and your own sentinels.

## Build

1. Create `bytesize.py` from a blank file.
2. Write four assertions first, at the bottom, and watch them fail.
3. Implement `format_bytes(n)` using SI units (1000).
4. Implement `parse_quantity(text)` with a full-match regex.

## Stretch

Add a `--binary` flag for KiB, MiB, GiB.

## Traps

> [!WARNING]
> `is` is not `==`. CPython caches small integers, so `is` sometimes works by
> accident. Use it only against `None` and sentinels.

> [!WARNING]
> `bool("False")` is `True`. Any non-empty string is truthy.
```

---

## Drills

`drills.json` is keyed by week number as a string. A session selects a week with
`cold_open: 1`. 8–12 drills per week.

```json
{
  "1": [
    {
      "id": "py1-01",
      "kind": "predict",
      "q": "What does this print?\n\n```python\nprint(0.1 + 0.2 == 0.3)\n```",
      "a": "`False`. Binary floating point. Use `math.isclose` or `Decimal`."
    }
  ]
}
```

`kind` is `predict`, `write`, or `fix`. Answers may contain markdown and are
rendered with the same renderer as sessions. The learner grades themselves; the
value is the retrieval attempt, not the check.

---

## Flashcards

`deck.json` is a flat array. IDs must be globally unique — prefix by course.

```json
[
  {
    "id": "py-003",
    "front": "`is` vs `==`",
    "back": "`==` compares values; `is` compares identity. Use `is` only for `None`, `True`, `False`, and sentinels.",
    "tag": "data"
  }
]
```

40–60 cards per course. One discrimination per card. If the back needs three
paragraphs, split it.

---

## Videos

A video is optional support, never the session. Keep it local, short, and fully
transcribed. Declare it in the session frontmatter:

```yaml
videos:
  - id: py-01-identity
    title: Why `is` is not `==`
    src: py-01-identity.mp4
    poster: py-01-identity.jpg
    captions: py-01-identity.vtt
    transcript: py-01-identity.md
    duration: 60
    credit: Local concept clip — silent text cards
    license: private
```

Files live under `content/<course>/media/`. Encode H.264/AAC MP4, strip metadata
with `ffmpeg -map_metadata -1`, keep each file under 60 MB, and provide a WEBVTT
caption file plus a markdown transcript with the same words. No iframes, remote
posters, autoplay, or external embeds. Run `tools/check_media.py`.

---

## Assessments

One `assessments.json` per course holds `checks`, `tests`, and an optional
`exam`:

- `checks` are 1–4 questions attached to a session; `after` names the heading
  slug emitted by the toc extension. Checks are ungraded and unlimited.
- `tests` cover `weeks: [...]`, pass at 0.8, have a time limit, and a retake
  cap. Every session in scope needs at least one question tagged with its slug.
- `exam` is comprehensive; every session needs a question tagged with its slug.

Question types: `single`, `multi`, `truefalse`, `short`, `predict`. Every
question needs an `explanation`. Never add free-text LLM grading. Answer keys
stay server-side; public GETs never include `answer`, `aliases`, or
`explanation`. Validate with `tools/qa_learning.py`.

A deep course that ships as a syllabus has no prose body yet, so the loader
synthesises one with a single `## Build` heading. An inline check for such a
session uses `after: build`. When prose is added, move the check to a real
heading such as `the-idea`; `qa_learning.py` fails if `after` names a heading
that does not exist. Checks are not duplicates of module-test or exam questions:
the check tests the idea at the point it is taught.

When the recorded attempt cap is used up, the UI offers an unrecorded practice
run. It uses the same questions and timer but creates no attempt row and cannot
count as a pass. The API uses `{"practice": true}` on start and submit.

---

## Coding problems

Add `content/<course>/problems/<id>.yaml`:

```yaml
id: py-01-format-bytes
course: python-reboot
session: 01-core-data-model
title: Format bytes
difficulty: easy
mode: function          # function | stdio
function: format_bytes
prompt: |
  Return a human-readable SI size.
starter: |
  def format_bytes(n: int) -> str:
      ...
cases:
  - {name: zero, args: [0], expected: "0 B", hidden: false}
  - {name: million, args: [1500000], expected: "1.5 MB", hidden: true}
limits: {seconds: 2, memory_mb: 128}
hints: ["Pick the largest unit whose value is at least 1."]
solution: |
  def format_bytes(n: int) -> str:
      ...
```

Use at least two visible and two hidden cases. `mode: stdio` uses `stdin` and
`expected_stdout` per case. The reference solution must pass every case through
the real judge; `tools/qa_learning.py` enforces that. Hidden inputs never appear
in a GET or a pre-pass submit response.

---

## Checklist before you commit a session

- [ ] One concept; the title does not need an "and".
- [ ] Objective is one verb-first sentence.
- [ ] Build artifact runs from a blank file.
- [ ] 2–3 done-when criteria, each checkable by a stranger.
- [ ] At least one rejection/edge case.
- [ ] `sources:` has one primary and one practice, URLs checked.
- [ ] `## Traps` names the specific mistake, not a generic warning.
- [ ] No "TODO", no placeholder prose, no invented output.
- [ ] `uv run python tools/qa.py --base http://127.0.0.1:8420` passes.
- [ ] `uv run python tools/check_sources.py` reports no dead links.

A draft session is honest. Fake prose is not.
