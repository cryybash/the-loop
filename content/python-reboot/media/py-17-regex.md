# Regex: name the shape

*Local concept clip · silent text cards · 1 minute*

**0:00** Regex: name the shape. Python Reboot, Day 17.

**0:12** A log line: `10.0.0.1 - - GET /admin HTTP/1.1`.

**0:24** The pattern `\b(?:\d{1,3}\.){3}\d{1,3}\b` matches four octet-shaped runs
separated by dots.

**0:36** Match the shape first. Validate the 0–255 ranges in code, not in your
head. A regex that tries to be a full IPv4 validator is harder to read than a
short regex plus four integer checks.

## What to carry into the build

Name the shape you are looking for before you type the pattern. Test it against
a real line, a line with a longer number, and a line with no match.
