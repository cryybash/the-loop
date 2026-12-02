---
day: 3
title: Git workflow and review
minutes: 75
type: build
objective: Produce a small, reviewable history and a change you can revert cleanly.
done_when:
- the history has coherent commits with reasons
- the revert restores the previous behaviour
- bisect identifies the breaking commit without manual guessing
sources:
- title: Pro Git
  url: https://git-scm.com/book/en/v2
  kind: primary
- title: GitHub Actions documentation
  url: https://docs.github.com/en/actions
  kind: primary
- title: Julia Evans — debugging and systems
  url: https://jvns.ca/
  kind: practice
---

## Why this matters

The history is the only record of why the service looks the way it does. When a
deploy goes bad at 23:00, the question is not "who wrote this line" but "what
changed, what did it assume, and what is the smallest safe undo". A history of
coherent commits answers that in seconds; a history of `wip` and `fix` answers it
in an hour of reading diffs. Review and rollback are the same skill seen from two
directions.

## The idea

A commit should be one decision. That is not tidiness for its own sake:
`git bisect` assumes every commit is a candidate you could have shipped. If
commit 4 adds a feature and commit 5 fixes its import, bisect can land on 4 and
report a breakage that never existed in any real state of the branch. Small
commits with a reason in the message keep every point on the line buildable.

Revert is the operation that matters under pressure. `git revert` records a new
commit that undoes a previous one, preserving history and staying bisectable.
`git reset` moves the branch and rewrites what came after, which is fine for local
work and destructive for anything shared.

```bash
git switch -c feature/retry-budget
git add -p                    # stage one hunk at a time
git commit -m "cap retries at 3 to bound worker latency"
git revert <sha>              # undo, keep the record
git bisect start <bad> <good>
git bisect run pytest -q tests/test_worker.py
```

`git bisect run` with a test command is the payoff: the machine finds the commit
in log2(n) runs, and you get a one-line answer instead of an afternoon of guesses.

## Build

1. Create a feature branch from a known-good commit and make three focused commits:
   a behaviour change, its test, and a configuration or docs update. Each message
   states the reason, not the file touched.
2. Write the pull-request description before you open the PR: what problem, what
   changed, how you verified it, and what you deliberately did not do.
3. Rework the branch so the test commit comes before the behaviour commit only if
   that ordering is honest — otherwise leave it and note why in the description.
4. Merge to `main`, then introduce a deliberately broken commit on a scratch
   branch: one line that makes a test fail. Add two unrelated good commits after
   it so bisect has something to search.
5. Run `git bisect start`, mark the bad and good commits, and drive it with
   `git bisect run <your test command>`. Record the commit it names.
6. `git bisect reset`, then revert the broken commit with `git revert`. Run the
   same test command to prove the previous behaviour is restored.
7. Save `git log --graph --oneline --all` and the bisect output side by side as
   evidence.

## Stretch

Revert a merge commit correctly. Create a branch, merge it, then `git revert -m 1`
the merge and confirm the first-parent side is restored. Then try reverting the
same merge again and explain, from the actual output, why the second revert does
not bring the feature back.

## Traps

> [!WARNING]
> `git reset --hard` on a branch someone else has pulled rewrites their history and
> turns their next pull into a conflict puzzle. On shared branches, use `revert`.
> The exception is a branch you own and have not pushed.

> [!WARNING]
> A commit that mixes a formatting sweep with a behaviour change makes both
> unreviewable and bisect useless. Separate them, even if the formatter ran first.

> [!WARNING]
> `git bisect` on commits that do not install or do not run the test suite tells
> you the wrong commit. Skip those with `git bisect skip`, and keep the dependency
> install out of the commit-by-commit loop.
