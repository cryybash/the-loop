---
day: 8
title: Persistence and boundaries
minutes: 90
type: build
objective: Put storage behind one boundary and prove data survives a restart.
cold_open: 2
done_when:
  - the API uses a store module and no endpoint builds SQL by hand
  - a created bookmark is still there after the server restarts
  - an integration test uses a temporary database and leaves no file behind
sources:
  - title: SQLite — Python interface
    url: https://docs.python.org/3/library/sqlite3.html
    kind: primary
  - title: SQLite — transactions
    url: https://www.sqlite.org/lang_transaction.html
    kind: primary
  - title: FastAPI — SQL databases
    url: https://fastapi.tiangolo.com/tutorial/sql-databases/
    kind: practice
---

## Why this matters

Storage is where a small service stops being a toy. It is also where the easiest
bugs live: a query built with string formatting, a connection shared across
requests, a transaction that commits halfway, or a test that writes to the
developer's real database. A boundary between the HTTP layer and the store keeps
those bugs in one place.

## The idea

A repository or store module owns SQL and transactions. The endpoint passes plain
values and receives plain rows. The store opens a connection per request (or uses a
small pool), sets `PRAGMA foreign_keys=ON`, and commits one logical operation.
Parameter binding is not optional.

```python
def create(con, url, title, tags):
    with con:                                  # transaction
        cur = con.execute(
            "INSERT INTO bookmarks(url, title) VALUES(?, ?)", (url, title)
        )
        bookmark_id = cur.lastrowid
        con.executemany(
            "INSERT INTO tags(bookmark_id, name) VALUES(?, ?)",
            [(bookmark_id, t) for t in tags],
        )
    return bookmark_id
```

`with con` commits on success and rolls back on exception. It is not the same as
closing the connection. A failed tag insert must not leave a bookmark without its
tags; the transaction is what makes that true.

## Build

1. Move the schema into `swe/app/schema.sql` and add a small `init_db()` that runs
   it when the database is missing.
2. Create `swe/app/store.py` with `list_bookmarks`, `create_bookmark`,
   `get_bookmark`, and `delete_bookmark`. All SQL lives here.
3. Wire the endpoints to the store. Use a dependency that opens a connection and
   closes it after the request.
4. Create a bookmark, stop the server, start it again, and list. The row must still
   be there.
5. Add an integration test with a temporary database path and a fixture that runs
   the schema. The test must remove the file afterwards.
6. Break a transaction on purpose (insert a tag that violates the foreign key) and
   prove the bookmark is not left behind.
7. Record the commands and the restart evidence in `swe/persistence.md`.

Keep the database inside `swe/data/` and git-ignored. A repository should not carry
runtime state.

## Stretch

Add a `DELETE` that removes the bookmark and its tags, and prove the cascade. Then
add a soft-delete column and explain which queries must change and which must not.

## Traps

> [!WARNING]
> f-strings in SQL are an injection bug and a performance bug. Bind values with
> `?` placeholders, including integers and identifiers you think are safe.

> [!WARNING]
> A single global connection shared by threads can corrupt state or serialise
> requests unexpectedly. Open per request or use a documented pool.

> [!WARNING]
> `PRAGMA foreign_keys=ON` is per connection. A new connection without it silently
> accepts orphan rows.
