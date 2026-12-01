---
day: 24
title: Retro + rebuild from memory
minutes: 120
type: review
objective: Prove the loop closed.
cold_open: 4
done_when:
  - snake.py runs from a blank file in 90 minutes with no reference
  - log.md names three things you would do differently
  - the four "how you'll know it worked" checks in the README pass
  - you can name the next course and why it comes next
sources:
  - title: Retrieval-based learning — a review
    url: https://learninglab.psych.purdue.edu/downloads/2025/2025_Karpicke_Retrieval_Based_Learning_Review.pdf
    kind: primary
  - title: Python docs — The tutorial
    url: https://docs.python.org/3/tutorial/
    kind: primary
  - title: Python Morsels — exercises
    url: https://www.pythonmorsels.com/
    kind: practice
---

## Why this matters

The point of the last 23 days was not the tools. It was the retrieval pathways.
Today you test them under conditions that do not flatter you: a blank file, a
timer, no notes, no autocomplete from a tutorial. Then you write down what the
test revealed. The retro is the artifact that turns a month of practice into a plan
for the next one.

## The idea

Generation beats review. Rebuilding `snake.py` from memory forces you to retrieve
the structure, the event loop, the collision check, and the rendering — not
recognise them on a page. The struggle is the mechanism; looking something up
after 20 minutes is fine, but note what you looked up.

A useful retro has three parts:

- **What I could generate** — the parts that came back without help.
- **What I had to look up** — the exact concept, not "loops".
- **What I would do differently** — one design decision and one process decision.

Spaced retrieval says you should revisit this in 7, 14, and 28 days. Put those
dates in the calendar now, not later.

## Build

1. Set a 90-minute timer. Blank file. Build a playable snake: grid, snake body,
   food, growth, collision, score, restart. Use `curses` or a simple text loop;
   no external libraries.
2. Do not open your old `snake.py`, the course, or an AI assistant. If you get
   stuck for more than 15 minutes, write the blocker in `log.md` and continue with
   the simplest thing that works.
3. When the timer ends, stop. Run it. If it does not run, fix only what prevents
   it from starting, for 10 more minutes.
4. Write `log.md`: what you generated, what you looked up, three things you would
   do differently, and the next three drills.
5. Run the four checks from the README: fresh install, empty database, every
   session route loads, one session completes and counts update.
6. Schedule the 7/14/28-day retests. Pick the next course: Networking runs
   parallel with Python weeks 2–3 for a security goal; C starts after week 3.

## Stretch

Rebuild `triage` from memory next week in 45 minutes, tests first. Compare the
result with the original. The diff is your real skill map.

## Traps

> [!WARNING]
> Opening the old code "just to check the structure" turns retrieval into
> recognition. The value is in the reconstruction, not the artifact.

> [!WARNING]
> Scope creep at minute 60 ("I'll add a menu") is how the timer wins. Ship the
> smallest playable version, then stop.

> [!WARNING]
> A retro with no dates and no next actions is a diary entry. End with three
> scheduled drills.
