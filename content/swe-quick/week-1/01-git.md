---
day: 1
title: Git and the commit graph
minutes: 75
type: build
objective: Build a small history with a branch, a conflict, and a merge you can explain.
cold_open: 1
done_when:
  - "`swe/git-log.txt` shows at least three commits, a branch, and a merge"
  - the conflict is resolved in a commit that explains the choice
  - "`git ls-files` contains no `.env`, key, or database file"
sources:
  - title: Pro Git — Git basics
    url: https://git-scm.com/book/en/v2
    kind: primary
  - title: git-merge documentation
    url: https://git-scm.com/docs/git-merge
    kind: primary
  - title: Learn Git Branching
    url: https://learngitbranching.js.org/
    kind: practice
---

## Why this matters

Git is the audit log of every decision you make in code. A clean history answers
"what changed, why, and can I undo it" without asking anyone. A messy history turns
a rollback into an archaeology project. The goal is not a pretty graph; it is a
record where each commit is a coherent change and each branch explains an intent.

## The idea

A commit is a snapshot plus a pointer to its parents. A branch is a movable name
for a commit. `HEAD` is where you are. The working tree is what you edit, the index
is what the next commit will contain, and the repository is the object store.

```bash
git status --short
git diff                 # working tree vs index
git diff --staged        # index vs HEAD
git add -p               # choose hunks
git commit -m "explain why"
git switch -c feature
git merge feature
```

Merge preserves the branch shape and creates a merge commit when histories
diverged. Rebase rewrites your commits onto another base and produces a linear
history; it is fine for local work you have not shared. Never rewrite a branch
someone else is using without coordinating.

`.gitignore` is not a security control for files already tracked. If a secret was
committed, rotate it; removing the file later does not remove it from history.

## Build

1. Create `swe/` and `git init`.
2. Add a `.gitignore` for `.venv/`, `*.db`, `.env`, and `__pycache__/`.
3. Make three commits: a README, a module, and a test. Each message says why, not
   just what.
4. Create a branch, change the same line as `main`, and merge. Resolve the conflict
   by hand and write a commit message that explains the choice.
5. Create a file named `.env` with a fake value, confirm `git status` ignores it,
   and show that `git check-ignore -v .env` names the rule.
6. Save `git log --graph --oneline --all` to `swe/git-log.txt`.
7. Run `git ls-files` and prove no secret or database file is tracked.

Use a fake value in `.env`. Do not put a real token in a file you might commit.

## Stretch

Use `git bisect` to find a commit that introduced a failing test. Create the bad
commit on purpose in a scratch branch, then bisect it. Explain how a smaller commit
makes bisect faster.

## Traps

> [!WARNING]
> `git add .` can stage a database, a virtualenv, or a secret. Check `git status`
> and use `git add -p` until the ignore rules are proven.

> [!WARNING]
> A committed secret stays in history. Deleting the file in a later commit is not
> enough; rotate the credential and, if needed, rewrite history deliberately.

> [!WARNING]
> `git reset --hard` discards uncommitted work. Know which changes are staged and
> which are only in the working tree before you run it.
