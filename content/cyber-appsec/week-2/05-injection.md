---
day: 5
title: Injection
minutes: 90
type: build
objective: Exploit SQL injection, command injection, and template injection, then fix each at the right layer.
cold_open: 2
done_when:
  - One lab per injection class is solved in the lab account
  - Each fix is in code, not a WAF rule
  - You can explain validation versus parameterisation without notes
sources:
  - title: OWASP cheat sheets — injection prevention
    url: https://cheatsheetseries.owasp.org/
    kind: primary
  - title: PortSwigger Web Security Academy — SQLi, OS command, SSTI labs
    url: https://portswigger.net/web-security
    kind: practice
  - title: CWE — injection weakness family
    url: https://cwe.mitre.org/
    kind: primary
---

## Why this matters

Injection has been at the top of the OWASP and CWE lists for twenty years
because the mistake is structural, not exotic. A developer builds a string, the
interpreter parses it, and the data the user supplied becomes part of the
program. Every variant — SQL, shell, template, LDAP, XPath, log injection — is
the same failure with a different parser.

That is good news. Learn the shape once and you can spot it in a language you
have never seen, in a code review, in five minutes. It is also the bug class most
likely to be a real finding in a real assessment, and the one where the fix is
small, teachable, and permanent. This is the session where you stop memorising
payloads and start seeing interpreters.

## The idea

An interpreter takes a string and decides what is code and what is data. When you
build that string by concatenation, you are the one making the decision, and you
will get it wrong for some input. When you use a binding API, the interpreter
makes the decision with the data already separated, and no input can change the
structure.

Three families, one shape:

- **SQL injection.** `' OR 1=1--` works because the quote closes the string
  literal and the rest becomes SQL syntax. The fix is a placeholder query, where
  the driver sends the statement and the values over separate paths.
- **Command injection.** `; id` works because the shell parses your string after
  the app concatenates it. The fix is an argument vector with no shell:
  `["ping", "-c", "1", host]`. The shell never sees the input.
- **Template injection.** `{{7*7}}` works because the template engine compiles
  user input as template source. The fix is to pass data as context, never to
  concatenate it into the template text.

```python
# SQL: data inside the statement
cur.execute(f"SELECT * FROM users WHERE name = '{name}'")   # injectable
cur.execute("SELECT * FROM users WHERE name = ?", (name,))  # bound

# shell: data inside the command string
os.system("ping -c 1 " + host)                              # injectable
subprocess.run(["ping", "-c", "1", host], check=True)       # argv, no shell

# template: data compiled as template source
render_template_string("Hello " + name)                     # injectable
render_template("hello.html", name=name)                    # value, not source
```

Detection follows the interpreter. SQL loves a quote: a single `'` produces an
error, a comment sequence changes the result set, and `ORDER BY n` tells you the
column count before a `UNION`. Command injection usually shows you the output of
your command in the response, or a timing difference if it does not. Template
injection is arithmetic first: `{{7*7}}` returning `49` means the engine evaluated
your input, and the error message often names the engine.

The fix is not "filter the input". Input validation is a good second layer, but
it is context-dependent and easy to bypass. The fix is to remove the concatenation
so there is no boundary to escape. Escaping functions fail when the context is
wrong — HTML-escaping a value that lands in JavaScript, or `addslashes` on a
multibyte charset — and blacklists fail on the payload you did not think of.

## Build

PortSwigger labs only, on your own academy account. Each lab is a contained app;
do not point any of this at a site you do not own.

1. **SQL injection.** Open a lab with a product filter or login form. Intercept the
   request in Burp, send it to Repeater, and add a single quote to the parameter.
   Look for an error or a changed result set. Then find the column count with
   `ORDER BY`, and use `UNION SELECT` to read a table you were not meant to see.
   Keep the proof small: one hidden value is enough.
2. **Command injection.** Find the feature that shells out — stock check, DNS
   lookup, image resize. Inject a separator and `whoami`, then `id`. If output is
   not reflected, use a timing probe (`; sleep 2`) rather than guessing. Keep
   delays to one or two seconds; you are sharing the lab.
3. **Template injection.** Put `{{7*7}}` in every reflected parameter until one
   returns `49`. Identify the engine from the syntax and error messages, then
   escalate to reading a configuration value. Stop at proof; you do not need
   remote code execution to write the finding.
4. Now build the fix. Write a 30-line local app (Flask, Express, whatever you
   know) with a vulnerable and a fixed endpoint for one of the three families.
   Show the payload working against `/vuln` and failing against `/fixed`. This is
   the step that turns knowledge into a habit.
5. Write the finding for each lab: request, response, impact, CWE (89 for SQL,
   78 for command, 1336 for template injection), and the code fix. The fix is the
   deliverable. A finding without one is a complaint.

## Stretch

Write a Semgrep rule that catches the vulnerable pattern in Python — an f-string
or `%`-formatted SQL statement passed to `execute`, and `shell=True` with a
non-constant command. Run it over an open-source project and triage the hits.
You will learn two things: how noisy a naive rule is, and why the fix belongs in
code review rather than in a scanner's blocklist.

## Traps

> [!WARNING]
> `addslashes`, `mysql_real_escape_string`, a WAF rule, and a blacklist are not
> parameterisation. They defend one encoding in one context and fail on the next.
> If the query is still built by concatenation, the bug is still there.

> [!WARNING]
> `subprocess.run(cmd, shell=True)` with an allowlist still invokes a shell.
> Argument injection also survives `shell=False`: a value beginning with `-` can
> become a flag. Use an allowlist of values, pass `--` where supported, and prefer
> APIs over command execution entirely.

> [!WARNING]
> Template injection is not XSS, and autoescaping does not save you. `{{7*7}}`
> working means the input was compiled as template source. Identify the engine
> before you payload, and never pass user input to `render_template_string`,
> `Template()`, or an equivalent eval-shaped API.
