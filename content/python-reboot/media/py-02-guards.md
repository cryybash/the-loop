# Guard clauses flatten the tree

*Local concept clip · silent text cards · 1 minute*

**0:00** Guard clauses flatten the tree. Python Reboot, Day 2.

**0:12** Check the failure first. Return, or raise. Then let the happy path
continue at the left margin.

**0:24** If the text is not digits, raise `ValueError`. Otherwise return the
integer.

```python
if not text.isdigit():
    raise ValueError("port must be digits")
return int(text)
```

**0:36** Nesting is a condition you keep in your head. Move it out. The reader
should be able to follow the success path without reconstructing every branch
above it.

## What to carry into the build

Write the rejection first. Name the failure in the exception message. Then write
the success path once, at the shallowest indentation you can manage.
