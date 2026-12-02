---
day: 17
title: Supply chain
minutes: 90
type: build
objective: Inventory a project's dependencies and prove one artifact's origin.
build: >-
  Generate a dependency inventory, check one package's provenance and signature or hash, and write the
  update and rollback policy for a vulnerable dependency.
done_when:
  - "the inventory lists direct and transitive dependencies with versions"
  - "one artifact's hash or signature is verified"
  - "the policy says who can approve an emergency update"
sources:
  - title: "SLSA — supply chain levels"
    url: https://slsa.dev/
    kind: primary
  - title: "CWE Top 25"
    url: https://cwe.mitre.org/top25/
    kind: practice
  - title: "NIST — Cybersecurity Framework 2.0"
    url: https://www.nist.gov/cyberframework
    kind: primary
---

## Why this matters

You do not ship your code. You ship your code plus four hundred packages you did not read,
built by people you have never met, downloaded from a registry that anyone can publish to.
One compromised maintainer account is a compromise of every project that installed the
next release.

Most teams can name their direct dependencies and nothing else. The question a supply-chain
review asks is simpler and harder: what exactly is in this build, and can I prove where it
came from?

## The idea

A dependency inventory is a graph, not a list. Direct dependencies bring transitive ones,
and the transitive ones are where the surprises live — the package nobody chose that
appears in the lockfile, the abandoned library three levels down.

Provenance answers three questions: **who** built the artifact, **from what** source, and
**can I verify it**. A hash proves you got the same bytes as whoever published them; a
signature or attestation proves who published them and, at higher SLSA levels, how. A
lockfile with hashes gives you integrity against corruption and against a registry swapping
the artifact. It does not tell you the maintainer was honest.

SLSA levels describe how much of the build you can trust: source and build definition,
then a hosted build service, then a hardened build platform with provenance you can verify.
Most projects sit at level 1 or 2; knowing where your critical dependencies sit is the
useful output, not a badge.

```bash
uv lock
uv tree --depth 3
python -m pip download --no-deps --only-binary :all: requests==2.32.3 -d dist/
python -m pip hash dist/*.whl
curl -s https://pypi.org/pypi/requests/2.32.3/json | jq -r '.urls[].digests.sha256'
```

The last two lines should agree. If they do not, stop and find out why before you install
anything — a mismatch is either corruption or substitution, and both are incidents.

## Build

Use a project you own — this repository is a fine candidate — and a package you actually
depend on.

1. Generate the inventory: `uv lock` if the project uses uv, or `pip freeze` in a clean
   virtualenv. Then produce the tree with `uv tree` or `pipdeptree`. Save both under
   `supply-chain/`.
2. Mark direct and transitive dependencies. Count them. Pick the three transitive
   dependencies with the fewest maintainers or the oldest last release, and note why they
   are interesting.
3. Choose one artifact to verify — a wheel, a container image, or a release tarball.
   Download it with `--no-deps` so you are checking the artifact itself.
4. Compute the hash locally and compare it with the hash published by the index. Record
   both strings and the command. If the package publishes an attestation or signature,
   verify that too and record the identity it was signed by.
5. Check the source: repository URL, release history, maintainer count, and whether the
   tagged release corresponds to the published artifact. A package whose repo and registry
   disagree is a finding even when the hash matches.
6. Write the update policy for a vulnerable dependency: who triages the advisory, who can
   approve an emergency update, the maximum time to patch by severity, and what evidence
   closes the ticket.
7. Write the rollback half. Name the previous version, how you restore it, and who can
   authorise a rollback at 2am. An update policy without a rollback path is a one-way door.
8. Add the inventory to CI so it is regenerated, not remembered. Note the command in the
   README so the next person can reproduce it.

## Stretch

Take a package you depend on and trace one release end to end: the commit, the tag, the
build logs or attestation, and the artifact hash. Write the three-line statement of what
you could and could not verify. The gaps are the honest answer, and they are the input to
your next dependency decision.

## Traps

> [!WARNING]
> A lockfile with hashes protects you from a swapped artifact, not from a malicious
> maintainer. The hash comes from the same registry that served the package. Verify against
> an independent source — an attestation, a signed release, a second registry — if the
> distinction matters for this dependency.

> [!WARNING]
> Typosquats and dependency confusion exploit names, not code. `reqeusts` installs a
> working package with a similar name, and an internal package name can be claimed on the
> public registry. Check the name character by character and pin the source index.

> [!WARNING]
> An emergency update that skips review is how a supply-chain compromise becomes a
> deployment. The policy needs a named approver, a deadline, and a rollback that has been
> tested — otherwise "emergency" means "nobody looked".
