---
day: 17
title: Queues and delivery semantics
minutes: 90
type: build
objective: Choose a delivery guarantee and make the producer and consumer agree.
done_when:
- the guarantee is documented
- the crash scenario produces the expected duplicate or loss
- the consumer can detect a repeated message
sources:
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: RabbitMQ — reliability
  url: https://www.rabbitmq.com/reliability.html
  kind: primary
---

## Why this matters

The moment work leaves the request, "did it happen" stops being a yes-or-no
question. A worker can die after doing the work but before acknowledging it, and
the queue will hand the message to someone else. That is not a bug to eliminate; it
is a guarantee to choose, document, and design around. Every "we lost the job" and
"it charged twice" incident traces back to a team that never named its delivery
semantics.

## The idea

Three guarantees, only two of which you can have cheaply. **At most once** delivers
without retry, so a crash means loss. **At least once** redelivers until acked, so a
crash means duplication. **Exactly once** is not a property of a broker; it is a
property of an effect that has been made idempotent, and it costs a dedupe key.

The order of operations is the whole design:

```python
msg = queue.reserve(timeout=30)          # claim, not delete
try:
    apply(msg.payload)                   # the effect
    store.mark_done(msg.id)              # dedupe record, same transaction as effect
    queue.ack(msg)                       # only now
except Exception:
    queue.nack(msg, requeue=True)        # redeliver
```

If the process dies between `apply` and `ack`, the message is redelivered and the
effect runs twice — which is why `mark_done` exists and why the consumer checks it
first. If the process dies between `apply` and `mark_done`, you have the same
duplicate with no record; the only real fix is to put the effect and the dedupe
record in one transaction.

## Build

1. Define a narrow queue interface: `publish(payload)`, `reserve()`, `ack(id)`,
   `nack(id, requeue)`. Implement it first in memory or on SQLite, so the semantics
   are yours and not hidden behind a broker.
2. Add a `processed` table keyed by message id, written in the same transaction as
   the effect.
3. Write the guarantee you are implementing at the top of `docs/queue.md`, in one
   sentence, plus what a duplicate would do to the user.
4. Publish one message with a payload that increments a counter.
5. In the consumer, apply the effect and then raise an exception before `ack`,
   simulating a crash exactly between the work and the acknowledgement.
6. Let the queue redeliver. Record the counter and the number of deliveries. The
   second delivery must be detected as a repeat and skip the effect.
7. Remove the dedupe check temporarily, re-run, and record the duplicate. Restore
   it.
8. Test the opposite failure: acknowledge before applying, then crash. Record the
   loss and explain why this variant is worse for your domain.

## Stretch

Add a visibility timeout: a reserved message that is never acked becomes available
again after N seconds. Test a worker that hangs past the timeout on a slow job, and
decide — with a dedupe key — whether the second delivery should be allowed to run
concurrently. That decision is the difference between a retry and a duplicate.

## Traps

> [!WARNING]
> Acknowledging before the work is done turns a crash into silent data loss, and it
> looks correct in every test where nothing crashes. Ack last, always.

> [!WARNING]
> Claiming "exactly once" because the broker says so ignores the process dying
> between the effect and the ack. Delivery is at-least-once; only an idempotent
> consumer gives you one effect.

> [!WARNING]
> An in-memory queue is not a queue: a restart loses everything and a second worker
> cannot see it. Fine for the exercise, never for the deploy.
