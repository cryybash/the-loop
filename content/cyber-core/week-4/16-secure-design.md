---
day: 16
title: Secure design
minutes: 90
type: build
objective: Turn a threat model into design decisions with tests.
build: >-
  Take a small feature, write the abuse cases, and choose three controls (validation, authorization,
  logging). Add one test or check per control.
done_when:
  - "each control maps to a threat and a test"
  - "the design names what is deliberately out of scope"
  - "one control is rejected because a simpler one covers the risk"
sources:
  - title: "OWASP ASVS"
    url: https://owasp.org/www-project-application-security-verification-standard/
    kind: primary
  - title: "NIST — Cybersecurity Framework 2.0"
    url: https://www.nist.gov/cyberframework
    kind: primary
  - title: "OWASP Web Security Testing Guide"
    url: https://owasp.org/www-project-web-security-testing-guide/
    kind: primary
---

## Why this matters

Most vulnerabilities are design decisions that were never written down: who may call this,
what happens when the ID belongs to someone else, what gets logged when it fails. By the
time a tester finds them, the fix is a refactor.

Secure design is cheaper than secure patching, but only if the design names the abuse
case and the test. A control nobody can test is a sentence in a slide.

## The idea

Work in one direction: data flow, then trust boundaries, then abuse cases, then controls,
then tests.

An **abuse case** is a misuse story with an actor, a goal, and a path: "an authenticated
customer changes the `account_id` in the request and reads another customer's invoices."
It is specific enough that you can write the test before the code.

A **control** is real when three things are true: it maps to an abuse case, it is enforced
on the server, and there is a check that fails when it is removed. Prefer the simplest
control that covers the risk. Two overlapping controls are not twice as safe; they are
twice as much to maintain, and one of them will rot.

Logging is a detection control, not a prevention control. It does not stop the abuse case;
it makes it visible. Design it as a second layer and say so, because "we log it" has never
prevented a read.

```python
def test_cross_tenant_read_is_denied(client, alice, bob):
    r = client.get(f"/orders/{bob.order_id}", headers=alice.auth)
    assert r.status_code == 404          # not 403: do not confirm existence
    assert bob.order_id not in r.text
```

That test is the control's proof. If somebody deletes the ownership check, it fails, and
it fails for the right reason.

## Build

Pick a feature you can describe in a paragraph: an invoice endpoint, a file upload, a
password reset, a webhook receiver.

1. Draw the data flow: where input enters, where it is stored, where it leaves, and which
   component makes each decision. One page, boxes and arrows.
2. Mark the trust boundaries: browser to API, API to database, API to third-party. Every
   boundary is a place where one side can lie to the other.
3. Write three abuse cases, one per boundary. Each gets an actor, a goal, a path, and the
   asset it reaches. Keep them concrete enough to test.
4. Choose three controls, one each for validation, authorization, and logging. For each,
   write the abuse case it addresses, where it is enforced, and what it does on failure
   (reject, log, alert).
5. Write the test for each control. Validation: a malformed or out-of-range value is
   rejected with the right status. Authorization: a second account cannot reach the first
   account's object. Logging: the rejection produces the event you expect, with the actor
   and the object.
6. Reject one control on purpose. Write the candidate, the threat it would address, the
   simpler control that already covers it, and why the complexity is not justified. A
   design that adds everything is a design that has not made a choice.
7. Write the out-of-scope section: what this feature deliberately does not defend against,
   and which control or system covers it. "Out of scope: rate limiting, handled at the
   gateway" is honest; silence is not.
8. Implement the three checks and make the tests pass. Then delete one check and confirm
   the test fails. A test that passes without the control is testing something else.
9. Hand the design to someone who did not write it and ask them to add an abuse case. If
   they can, the boundaries are clear; if they cannot, the diagram is missing a component.

## Stretch

Add a fourth abuse case that crosses two boundaries at once — a webhook that triggers an
internal fetch, or an upload that is later served to another user. Then decide whether the
existing controls cover it or whether the design needs a new one. Most real incidents live
in these compositions.

## Traps

> [!WARNING]
> A control with no threat behind it is decoration, and it will be removed by the first
> person who has to maintain it. Every control in the design should point at an abuse case
> and a test, or it should not be there.

> [!WARNING]
> Client-side validation is a usability feature. The server either validates the value or
> it does not, and the test must call the server directly. A green browser test proves the
> form works, not that the API is safe.

> [!WARNING]
> Logging does not prevent the abuse case it records. Counting it as the control for a
> threat hides the fact that the read still happened. Add the prevention control, then log
> it.
