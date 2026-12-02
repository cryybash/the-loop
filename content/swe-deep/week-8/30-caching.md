---
day: 30
title: Caching and invalidation
minutes: 90
type: build
objective: Add a cache with a stated invalidation rule and a measurable hit rate.
done_when:
- the cache key and invalidation rule are documented
- a stale read is reproduced and bounded
- the hit rate is measured, not assumed
sources:
- title: Google SRE Book
  url: https://sre.google/sre-book/table-of-contents/
  kind: primary
- title: The Twelve-Factor App
  url: https://12factor.net/
  kind: primary
- title: PostgreSQL documentation
  url: https://www.postgresql.org/docs/
  kind: primary
---

## Why this matters

A cache is a bet that stale data is acceptable for a while. That bet is fine for a
public catalogue and catastrophic for a permission check. The failure is not a slow
request; it is one tenant seeing another tenant's record, or a user seeing data
after they revoked access. The work is not adding the cache — it is choosing the
key and the invalidation rule, and proving the staleness is bounded.

## The idea

The cache key must contain every input that changes the answer. That includes the
tenant, the user's permissions if the response depends on them, the filter, and the
page. A key of `record:{id}` in a multi-tenant service is a cross-tenant leak
waiting for a cache hit:

```python
key = f"record:{tenant_id}:{record_id}:v{schema_version}"
value = cache.get(key)
if value is None:
    value = repo.get(tenant_id, record_id)
    cache.set(key, value, ttl=60)
```

Two invalidation strategies, and you should know which you chose. TTL is simple and
bounds staleness by the TTL; it does not remove stale data when the source changes.
Explicit invalidation deletes or bumps the key on write, which is fresher and easy
to get wrong when a second write path appears. Most systems use both: TTL as a
safety net, explicit delete for correctness on the write path.

Also guard the stampede. A popular key that expires under load sends every worker to
the database at once. A short lock, or serving the stale value while one worker
refreshes, is the difference between a cache and a thundering herd.

## Build

1. Pick one read path and write down why stale data is acceptable there and for how
   long. If you cannot, pick a different path.
2. Define the key from every input: tenant, id, and any version or permission input.
   Write the key format in `docs/caching.md`.
3. Add a TTL and, on the write path, an explicit invalidation. Show both in the
   doc as one rule.
4. Measure the hit rate: hits divided by (hits plus misses), from a counter, not
   from wall-clock speed. Record it under a fixed workload.
5. Reproduce staleness: read, update the source directly in the database, read
   again, and show the old value. Then wait out the TTL or trigger the invalidation
   and show the new value.
6. Prove the bound: with the TTL in place, the stale read cannot outlive TTL plus
   one request. State that in the doc and test it with a short TTL.
7. Attempt a cross-tenant read with a populated cache and assert it misses, not
   hits. Remove the tenant from the key and confirm the test fails.
8. Measure the hit rate after the change and compare with the uncached baseline.

## Stretch

Add stale-while-revalidate: serve the cached value past its soft TTL while one
worker refreshes. Then measure p99 with the cache warm versus cold and decide
whether the extra staleness window is worth it for this path.

## Traps

> [!WARNING]
> A cache key without the tenant or the permission context serves one user's data
> to another. The key is an authorization boundary; treat it like one.

> [!WARNING]
> Caching the result of an authorization check, or caching before the check runs,
> turns a revoked permission into an allowed request until the entry expires.

> [!WARNING]
> "Hit rate looks good" from a fast response is not a measurement. Count hits and
> misses; a cache that always misses still returns quickly when the source is warm.
