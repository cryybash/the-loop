# Why `is` is not `==`

*Local concept clip · silent text cards · 1 minute*

**0:00** Why `is` is not `==`. Python Reboot, Day 1.

**0:12** Two different questions. `==` asks: same value? `is` asks: same
object?

**0:24** `0 == 0.0` is `True`. `0 is 0.0` is `False`. `b"abc" == "abc"` is
`False`, because bytes and text are different worlds.

**0:36** Use `is` for `None`, `True`, `False`, and your own sentinels. Use
`==` for everything else. CPython sometimes caches small values, so `is` can
appear to work by accident. That is an implementation detail, not a promise.

## What to carry into the build

Before you compare two values, ask what question you are actually asking. If
you mean "same value", write `==`. If you mean "the one and only `None`", write
`is None`.
