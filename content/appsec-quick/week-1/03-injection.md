---
day: 3
title: Injection in SQL, shell, and templates
minutes: 75
type: build
objective: Reproduce three injection sinks in one local app and close each at the right boundary.
done_when:
  - "`/search?q=' OR 1=1 --` returns every note, and after the fix the same request returns none"
  - "`/export?name=notes.txt; touch INJECTED` creates `INJECTED` before the fix and does not after it"
  - "`/render?t={title.__class__}` prints a class object before the fix and the literal text after it"
sources:
  - title: OWASP — SQL Injection Prevention Cheat Sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html
    kind: primary
  - title: OWASP — OS Command Injection Defense Cheat Sheet
    url: https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html
    kind: primary
  - title: PortSwigger Web Security Academy — SQL injection labs
    url: https://portswigger.net/web-security/sql-injection
    kind: practice
---

## Why this matters

Injection is the bug family that turns a data field into an instruction. It shows
up in SQL, in shell commands, in template engines, in LDAP, and in every other
place a string is parsed as a program. The fix is not a better filter; it is
keeping the program and the data in separate channels. Once you can see that, the
individual languages stop mattering.

## The idea

Every interpreter has a grammar. If untrusted text is concatenated into the
program before parsing, the text can add grammar. If the text is passed beside the
program and bound as a value, it can only ever be a value.

```python
# vulnerable: one string, so the input can add syntax
cur.execute(f"SELECT id, title FROM notes WHERE title LIKE '%{q}%'")
subprocess.run(f"cp lab/{name} /tmp/export", shell=True)

# safe: the program is fixed; the value travels separately
cur.execute("SELECT id, title FROM notes WHERE title LIKE ?", (f"%{q}%",))
subprocess.run(["cp", str(path), "/tmp/export"], shell=False, check=True)
```

SQL placeholders work because the statement is parsed before the value is bound;
the database never re-parses the value as SQL. `shell=False` with an argument list
works because no shell parses the filename; it does not make the *path* safe, so
you still constrain it to a known directory and name. Template engines follow the
same rule: the template is trusted code, the values are data. If the user supplies
the template, they supply code.

## Build

1. Seed three notes. Add `GET /search?q=` that builds the SQL with an f-string and
   returns matching titles as JSON.
2. Send `q=' OR 1=1 --` with `curl -G --data-urlencode`. Confirm all rows come
   back. Save the request line and response to `lab/03-findings.md`.
3. Add `GET /export?name=` that copies `lab/<name>` to `/tmp/export` through
   `shell=True`. Send `name=notes.txt; touch INJECTED`, then `ls INJECTED`.
   Use only that marker: no deletion, no network.
4. Add `GET /render?t=` that calls `t.format(title=row[0], body=row[1])`. Send
   `t={title.__class__}` and record what is printed.
5. Fix all three. Parameterise the query; replace the shell with an argv list and
   an allowlist regex `^[a-z0-9_-]+\.txt$`; render with `string.Template` and
   `safe_substitute`, so only `$title` and `$body` are substituted.
6. Replay each payload and record the after state. The SQL payload returns an
   empty list, the export returns 400, and the render returns the literal string.
7. Add one paragraph naming the shared defect in the three cases.

## Stretch

Add a sort parameter, `?order=title`, and show that placeholders cannot bind a
column name. Fix it with an allowlist mapping `title` and `id` to fixed SQL
fragments, and explain why string interpolation is still wrong here.

## Traps

> [!WARNING]
> Escaping quotes is not parameterisation. `q.replace("'", "''")` fails in numeric
> contexts, misses other metacharacters, and still concatenates; the statement must
> be parsed before the value arrives.

> [!WARNING]
> A blacklist of `'` or `;` is a puzzle, not a control. Encoding, case, and
> alternate syntax get around it, and the vulnerable sink is still there when the
> filter is bypassed or removed.
