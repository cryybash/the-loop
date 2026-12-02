---
day: 4
title: Debugging and profiling
minutes: 90
type: build
objective: Find a bug and a bottleneck with evidence, then prove the fix.
done_when:
- the reproduction is a command or test, not a memory
- the diagnosis names the line or the measured bottleneck
- the fix is verified by the same reproduction
sources:
- title: Julia Evans — debugging and systems
  url: https://jvns.ca/
  kind: practice
- title: Python docs — pdb
  url: https://docs.python.org/3/library/pdb.html
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
---

## Why this matters

Debugging by reading code and changing things until the symptom stops is how a
one-line bug becomes a three-day branch. The professional version is unglamorous:
turn the report into a command that fails, let evidence narrow the space, then
prove the fix with that same command. The same discipline applies to "it is slow",
except the evidence is a profile rather than a traceback.

## The idea

Two rules. First, reproduction precedes diagnosis: if you cannot make it fail on
demand, you are not fixing a bug, you are editing. Second, change one thing per
experiment, and write down what you expect before you run it — the surprise is
where the information is.

For the "slow" half, intuition is close to worthless in Python. `cProfile` ranks
functions by cumulative time (including callees, which is what you usually want to
fix); `time.perf_counter` around a candidate block answers a narrower question;
a sampling profiler answers "where is the process actually spending wall time"
when the cost is I/O or C code.

```python
import cProfile, pstats

prof = cProfile.Profile()
prof.enable()
for _ in range(50):
    run_one_request()
prof.disable()
pstats.Stats(prof).sort_stats("cumulative").print_stats(12)
```

Fifty iterations is deliberate: one run drowns in import and first-call overhead,
and the ranking changes between one run and fifty.

## Build

1. Take a failing case from the service and write it as a single command: a pytest
   test, or a script with a fixed seed and fixture. Commit it before you fix it.
2. Confirm it fails for the reason you think. If the traceback is somewhere else,
   the reproduction is wrong — fix the reproduction first.
3. Instrument rather than guess: set a breakpoint with `breakpoint()` or
   `python -m pdb`, or add a temporary structured log at the boundary. Step until
   the value you believed is false.
4. Write down the diagnosis in one sentence, naming the line or condition.
5. Fix that line. Run the reproduction. If it passes, revert the instrumentation.
6. Pick one slow function, wrap the same workload in `cProfile` for at least 50
   iterations, and record the top five by cumulative time.
7. Change one thing the profile justifies — a query, an algorithm, an allocation
   in a loop. Re-profile with the same iteration count and record before/after.
8. Save both profiles' top-five lines to `docs/debug-evidence.md` with the command
   that produced them.

## Stretch

Reproduce a failure that only happens under concurrency: two threads incrementing
a shared counter, or two connections doing read-modify-write. Use logging with a
thread or request id to show the interleaving, then fix it and re-run the
reproduction twenty times. A bug that appears once in twenty runs is not fixed
until the loop is quiet.

## Traps

> [!WARNING]
> Leaving `breakpoint()` or `pdb.set_trace()` in committed code can hang a CI job
> or, worse, a worker that has no terminal. Grep for it before you push, and add a
> pre-commit hook if you keep forgetting.

> [!WARNING]
> Profiling with a debugger attached, or with print statements inside the measured
> loop, measures your instrumentation. Profile the unmodified code path.

> [!WARNING]
> Optimising the function at the top of the profile without checking how often it
> is called can make the code uglier for no wall-clock gain. Cumulative time tells
> you where time goes; call count tells you whether it is worth it.
