---
day: 7
title: Transactions and isolation
minutes: 90
type: build
objective: Prove what a transaction protects and what it does not.
done_when:
- the failure is reproduced with two sessions
- the fix names the isolation level or lock
- the test repeats the scenario and passes
sources:
- title: PostgreSQL documentation
  url: https://www.postgresql.org/docs/
  kind: primary
- title: SQLite documentation
  url: https://www.sqlite.org/docs.html
  kind: primary
- title: Use The Index, Luke
  url: https://use-the-index-luke.com/
  kind: practice
---

## Why this matters

A transaction is the only thing standing between two concurrent requests and a
number that is wrong forever. The failure is quiet: no exception, no log line, just
a counter that lost an increment or a balance that went negative. Reproducing it
needs a second connection and a deliberate pause, which is exactly why it survives
in code that "works fine" in testing.

## The idea

Isolation levels name which anomalies the database promises to prevent. Read
committed (the usual default) prevents dirty reads but not lost updates: two
transactions read the same row, both compute from the old value, both write, and
the second overwrites the first. A single-statement `UPDATE x = x + 1` does not
have this problem because the database reads and writes atomically; a
read-modify-write across two statements does.

```python
# lost update: read here, decide here, write much later
row = conn.execute("SELECT credits FROM accounts WHERE id = 1").fetchone()
spent = compute(row["credits"])
time.sleep(0.2)                                  # or just a slow request
conn.execute("UPDATE accounts SET credits = ? WHERE id = 1", (spent,))

# fix: make the row exclusive for the duration of the decision
row = conn.execute(
    "UPDATE accounts SET credits = credits - ? WHERE id = 1 AND credits >= ? RETURNING credits",
    (amount, amount),
).fetchone()
```

The single conditional `UPDATE ... RETURNING` is often the best fix: it is atomic,
it enforces the invariant in the `WHERE`, and it needs no explicit lock. When the
decision genuinely needs several rows or several statements, `SELECT ... FOR
UPDATE` holds those rows until commit — for exactly as long as your transaction
stays open, so keep the transaction short.

## Build

1. Create a table with one integer column and seed it to a known value.
2. Open two connections from the same process. In each, run the same read, pause,
   compute, write sequence with an explicit sleep between read and write.
3. Show the final value is one write short of the expected total. Save both
   connections' output as your reproduction.
4. Wrap the same sequence in a transaction. Show that wrapping alone does not fix
   it under read committed — the anomaly is about the decision, not the commit.
5. Fix it two ways: the conditional single-statement `UPDATE ... RETURNING`, and
   `SELECT ... FOR UPDATE` with an explicit transaction. Keep both.
6. Re-run the two-connection scenario for each fix twenty times; both must end at
   the expected value every time.
7. Record the before/after table in `docs/transactions.md` with the isolation level
   and the exact lock or statement that makes the fix work.

## Stretch

Add a second anomaly: a write skew across two rows (two doctors both go off call
because each sees the other on call). Fix it with a predicate-level guarantee —
`SERIALIZABLE` with retry on serialization failure, or an explicit lock on the
shared row — and measure how many attempts a retry loop actually needs.

## Traps

> [!WARNING]
> Holding a transaction open across an HTTP call or a queue publish serialises your
> requests behind the slowest dependency. Keep the transaction to the reads and
> writes, and do the side effect after commit.

> [!WARNING]
> `SELECT ... FOR UPDATE` on a column with no index locks every row the scan
> touches, including rows you did not mean to touch. Lock by primary key, or accept
> the table lock knowingly.

> [!WARNING]
> An ORM's session is not automatically a transaction. If autocommit is on, each
> statement commits and the read-modify-write splits again. Check where the
> transaction actually begins, not where the `with` block is indented.
