---
day: 7
title: Dependencies, lockfiles, and an SBOM
minutes: 75
type: build
objective: Pin and audit a small dependency set, then produce an SBOM you can hand to someone else.
done_when:
  - "`requirements.in` pins every direct dependency to an exact version, and `requirements.lock` records the full resolved tree with hashes"
  - "`pip-audit -r requirements.lock` output is saved with a decision for every advisory, and `--require-hashes` rejects a lock with one altered hash"
  - "`lab/07-sbom.json` parses as JSON, declares `CycloneDX`, and lists every installed package with a name, version, and purl"
sources:
  - title: NIST SP 800-218 — Secure Software Development Framework
    url: https://csrc.nist.gov/pubs/sp/800/218/final
    kind: primary
  - title: SLSA — build levels specification
    url: https://slsa.dev/spec/v1.0/levels
    kind: primary
  - title: OWASP — Dependency-Check
    url: https://owasp.org/www-project-dependency-check/
    kind: practice
---

## Why this matters

Most of the code you ship was written by someone else, and you will not read it.
That is fine only if you know which versions you ship and can answer "are we
affected?" when a CVE lands. A version range means two installs can differ; an
SBOM turns that question into minutes instead of a week.

## The idea

Three artefacts, three jobs. Pinning says which versions you intend. A lockfile
records the full resolved tree, transitive dependencies included, and hashes make a
substituted artefact detectable at install. An SBOM is an inventory of what you
ship, in a format someone else can consume.

Audit tools compare versions against advisory databases. They answer "is there a
known advisory for this version", not "is the vulnerable function reachable". A
clean run describes the database at that moment, not safety.

SLSA is a different axis: how the artefact was built and who could influence it.
An SBOM says what is inside; SLSA says whether to trust the box.

```text
# requirements.in
requests==2.32.3
click==8.1.7

python3 -m pip install uv pip-audit
uv pip compile requirements.in -o requirements.lock --generate-hashes
uv pip sync requirements.lock
pip-audit -r requirements.lock | tee lab/07-audit.txt
```

`uv pip sync` installs exactly the lock; `pip install --require-hashes -r
requirements.lock` is the pip equivalent and rejects any digest mismatch.

## Build

1. Create `deps/` with `requirements.in` containing the two pinned lines above.
2. Create and activate a virtualenv, install `uv` and `pip-audit`, then compile
   and sync. Confirm `pip freeze` matches the lock's versions.
3. Run `pip-audit -r requirements.lock` and save it. For each advisory record the
   id, range, fixed version, and decision; a clean run is a dated result too.
4. Write `sbom.py`: read `pip freeze --all`, split on `==`, and emit CycloneDX
   JSON with lowercase names and `pkg:pypi/<name>@<version>` purls.
5. Run `python3 sbom.py > lab/07-sbom.json` and validate it with
   `python3 -m json.tool`; every lock package appears once.
6. Copy the lock, change one hash character, and run `pip install
   --require-hashes --dry-run -r lab/tampered.lock`; save the rejection.
7. Add a short policy to `lab/07-supply.md`: who triages an advisory, how fast for
   critical versus low, what "not reachable" must be backed by, and when the SBOM
   is regenerated.

## Stretch

Add a staleness check: recompile to a temporary file and fail if it differs from
the committed lock. Explain why a lock CI does not enforce is documentation.

## Traps

> [!WARNING]
> A lockfile that CI ignores is decorative. If the pipeline runs
> `pip install -r requirements.in` or resolves ranges, the hashes and exact
> versions never reach production.

> [!WARNING]
> An SBOM lists what you ship, not what loads at runtime. A plugin fetched at
> startup, a vendored copy, or a container layer added later is invisible unless
> you inventory it too.
