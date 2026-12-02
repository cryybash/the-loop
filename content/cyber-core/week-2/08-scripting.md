---
day: 8
title: Scripting for security
minutes: 90
type: build
objective: Automate one repeated task and make it fail safely.
build: >-
  Write `portcheck.py` that reads a target file, attempts TCP connects with a timeout, and writes JSONL
  results, with `--dry-run` and a rate limit. Run it against the lab and reconcile the output with nmap.
done_when:
  - "`--dry-run` prints the plan and opens zero sockets"
  - "output is one JSON record per attempt, with timestamp, target, result, and error"
  - "your results agree with nmap on three hosts, and any disagreement is explained"
sources:
  - title: "Python standard library — socket, json, argparse"
    url: https://docs.python.org/3/library/
    kind: primary
  - title: "OverTheWire — shell and scripting drills"
    url: https://overthewire.org/wargames/
    kind: practice
  - title: "Exercism — Python track for interleaved practice"
    url: https://exercism.org/tracks/python
    kind: practice
---

## Why this matters

Every engagement has a loop you run forty times: read targets, try a port, record the
answer, move on. Doing it by hand is slow and unrepeatable; doing it carelessly is how a
script becomes an accidental denial of service or a scan of the wrong subnet.

The security-specific part is not the socket call. It is the dry run, the rate limit,
and the record — the three things that make an automated action reviewable before and
after it happens.

## The idea

A scanner is a loop with three safety rails.

**A plan you can read.** `--dry-run` computes the full work list — every target, port,
timeout, and the expected duration — and opens nothing. If the plan is wrong, the run
would have been wrong, and you found out for free.

**A budget you cannot exceed.** A rate limit is a promise about packets per second.
Implement it as a shared clock, not a `sleep` inside each worker, or ten threads will
each politely sleep and collectively send ten times the rate you promised.

**A record you can replay.** One JSON object per attempt, appended and flushed, with
timestamp, target, port, result, error, and elapsed time. A timeout is a result. A
refusal is a result. Silence is not.

```python
import argparse, json, socket, time

ap = argparse.ArgumentParser()
ap.add_argument("targets")
ap.add_argument("--ports", default="22,80,443")
ap.add_argument("--timeout", type=float, default=1.0)
ap.add_argument("--rate", type=float, default=5.0, help="attempts per second")
ap.add_argument("--dry-run", action="store_true")
args = ap.parse_args()

targets = [t.strip() for t in open(args.targets) if t.strip()]
ports = [int(p) for p in args.ports.split(",")]
plan = [(t, p) for t in targets for p in ports]
if args.dry_run:
    print(f"{len(plan)} attempts over ~{len(plan)/args.rate:.1f}s")
    raise SystemExit(0)
```

The dry-run branch exits before any socket exists. That is the property worth testing:
not "it printed something", but "it opened zero sockets", which you can verify with
`strace -f -e trace=connect` or by watching the target's log.

## Build

Work in `engagements/004/portcheck/`, against the lab segment only.

1. Write `targets.txt` from the RoE and load it with a comment-aware parser — blank
   lines and `#` lines skipped, addresses validated with `ipaddress.ip_address`.
2. Build the plan as a list of `(target, port)` tuples. Print the count, the estimated
   duration from the rate limit, and the first and last five entries in `--dry-run`.
3. Implement the attempt with `socket.create_connection((host, port), timeout=...)`.
   Catch `ConnectionRefusedError`, `socket.timeout`, `OSError`, and `socket.gaierror`
   separately so the `error` field names the actual failure instead of `"failed"`.
4. Implement the rate limiter as a token bucket or a `next_allowed` timestamp shared by
   all workers. If you use threads, prove the limit holds: log the send times and
   compute the maximum attempts in any one-second window.
5. Write one JSON line per attempt to `results.jsonl`, with `ts` in UTC ISO 8601,
   `target`, `port`, `result` (`open`/`closed`/`timeout`/`error`), `error`, and
   `elapsed_ms`. Flush after each line so a Ctrl-C keeps what you have.
6. Add `--max-attempts` and refuse to start when the plan exceeds it unless `--force` is
   passed. Fail-safe means the dangerous path needs an explicit flag.
7. Run `--dry-run`, then the real run against three lab hosts. Time it and compare with
   the estimate from the plan.
8. Run nmap against the same three hosts and ports with `-sT -Pn`. Reconcile per host and
   port: where you disagree, decide whether it is a timeout, a filtered port, or nmap's
   own retry behaviour, and write the explanation.
9. Add a `--no-dns` switch or resolve once up front. A per-attempt `getaddrinfo` doubles
   the traffic and makes your timing meaningless.

## Stretch

Add retries with jitter and a `--resume` that skips `(target, port)` pairs already
present in `results.jsonl`. Then break your own script: point it at a closed port with a
100 ms timeout and show that the record says `timeout`, not `closed`. A resume that
silently drops attempts is worse than no resume.

## Traps

> [!WARNING]
> `connect()` succeeding does not mean the service is what you think. It means something
> accepted a TCP handshake — a proxy, a load balancer, or a tarpit will all say yes. Read
> a banner or speak the protocol before you record a service.

> [!WARNING]
> Concurrency quietly breaks a per-worker sleep-based rate limit. Five workers each
> sleeping 200 ms send twenty-five attempts per second, not five. Measure the actual rate
> from your own log, not from the configuration value.

> [!WARNING]
> Catching every exception as "closed" erases the distinction the report depends on. A
> timeout, a refusal, and a DNS failure are three different facts about the target, and
> only one of them is about the port being closed.
