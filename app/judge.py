"""A deliberately small local code judge.

User code never runs in the FastAPI process. Each run happens in a fresh,
resource-limited subprocess inside a network namespace. On this host bwrap also
gives us a read-only system and a single writable work directory; where bwrap is
missing we fall back to ``unshare -Urn`` (network isolation only) and where
neither works we refuse to run. That refusal is the point: no silent egress.

This is a convenience for one local learner, not a hostile-code sandbox.
"""

from __future__ import annotations

import contextlib
import json
import math
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
JUDGE_DIR = ROOT / "data" / "judge"
MAX_CODE = 100_000
MAX_STREAM = 64 * 1024
DEFAULT_SECONDS = 2
DEFAULT_MEMORY_MB = 256

_lock = threading.Lock()

HARNESS = r'''
import contextlib, importlib.util, io, json, os, resource, runpy, signal, sys

class CaseTimeout(BaseException):
    pass

class Capped(io.StringIO):
    def __init__(self, limit=8192):
        super().__init__()
        self.limit = limit

    def write(self, text):
        if self.tell() >= self.limit:
            return 0
        return super().write(text[: self.limit - self.tell()])

def _alarm(signum, frame):
    raise CaseTimeout()

def _normalise(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=repr)

def _load(path):
    spec = importlib.util.spec_from_file_location("solution", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def main():
    os.umask(0o077)
    with contextlib.suppress(ValueError, OSError):
        resource.setrlimit(resource.RLIMIT_NPROC, (32, 32))
    with open("cases.json", encoding="utf-8") as fh:
        payload = json.load(fh)
    mode = payload["mode"]
    function = payload.get("function") or ""
    seconds = int(payload.get("seconds") or 2)
    results = []
    user_stdout, user_stderr = Capped(), Capped()
    real_out, real_err, real_in = sys.stdout, sys.stderr, sys.stdin
    signal.signal(signal.SIGALRM, _alarm)
    try:
        with contextlib.redirect_stdout(user_stdout), contextlib.redirect_stderr(user_stderr):
            module = _load("solution.py")
            fn = getattr(module, function, None) if mode == "function" else None
            if mode == "function" and not callable(fn):
                raise RuntimeError("function %r not found" % function)
            for case in payload["cases"]:
                passed, error = False, ""
                try:
                    signal.alarm(seconds)
                    if mode == "function":
                        got = fn(*case.get("args", []))
                    else:
                        sys.stdin = io.StringIO(case.get("stdin", ""))
                        out = Capped(65536)
                        with contextlib.redirect_stdout(out):
                            runpy.run_path("solution.py", run_name="__main__")
                        got = out.getvalue()
                    signal.alarm(0)
                    passed = _normalise(got) == _normalise(case.get("expected"))
                except CaseTimeout:
                    error = "timeout"
                except BaseException as exc:
                    error = ("%s: %s" % (type(exc).__name__, exc))[:240]
                finally:
                    signal.alarm(0)
                    sys.stdin = real_in
                results.append({"name": case["name"], "passed": passed, "error": error})
    except BaseException as exc:
        results.append({"name": "__harness__", "passed": False,
                        "error": ("%s: %s" % (type(exc).__name__, exc))[:240]})
    finally:
        signal.alarm(0)
        sys.stdout = real_out
        sys.stderr = real_err
    with open("result.json", "w", encoding="utf-8") as fh:
        json.dump({
            "results": results,
            "stdout": user_stdout.getvalue()[-8192:],
            "stderr": user_stderr.getvalue()[-8192:],
        }, fh)

main()
'''


def _python_paths() -> tuple[str, str | None]:
    """Return a sandbox-visible interpreter and an extra read-only bind."""
    exe = Path(sys.executable).resolve()
    base = Path(sys.base_prefix).resolve()
    bind = str(base) if str(base).startswith(str(Path.home())) else None
    if not exe.is_file():  # pragma: no cover - defensive
        return sys.executable, bind
    return str(exe), bind


def _bwrap_base() -> list[str]:
    exe, extra = _python_paths()
    cmd = [
        "bwrap",
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        "--cap-drop",
        "ALL",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/bin",
        "/bin",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib64",
        "/lib64",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/tmp",
    ]
    if extra:
        cmd += ["--ro-bind", extra, extra]
    return cmd


@lru_cache(maxsize=1)
def sandbox() -> tuple[str | None, str]:
    """Probe once. Return (mode, detail); mode is bwrap, unshare, or None."""
    exe, _ = _python_paths()
    if shutil.which("bwrap"):
        try:
            probe = subprocess.run(
                [*_bwrap_base(), "--", "/usr/bin/true"],
                capture_output=True,
                timeout=4,
            )
            if probe.returncode == 0:
                return "bwrap", f"bwrap + unshare-all; interpreter {exe}"
        except (OSError, subprocess.SubprocessError):
            pass
    if shutil.which("unshare"):
        try:
            probe = subprocess.run(
                ["unshare", "-Urn", "true"],
                capture_output=True,
                timeout=4,
            )
            if probe.returncode == 0:
                return "unshare", "unshare -Urn (network isolation only)"
        except (OSError, subprocess.SubprocessError):
            pass
    return None, "judge unavailable: network isolation required"


def available() -> dict[str, Any]:
    mode, detail = sandbox()
    return {"available": mode is not None, "mode": mode, "detail": detail}


def _limits(memory_mb: int, cpu_seconds: int) -> None:
    def apply() -> None:
        os.umask(0o077)
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))
        limit = max(32, memory_mb) * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    return apply


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
    os.chmod(path, 0o600)


def sweep(max_age_hours: int = 24) -> None:
    if not JUDGE_DIR.exists():
        return
    cutoff = time.time() - max_age_hours * 3600
    for item in JUDGE_DIR.iterdir():
        try:
            if item.is_dir() and item.stat().st_mtime < cutoff:
                shutil.rmtree(item, ignore_errors=True)
        except OSError:
            continue


def _case_payload(problem: dict[str, Any], cases: list[dict[str, Any]]) -> dict[str, Any]:
    mode = problem.get("mode", "function")
    out = []
    for case in cases:
        row = {"name": str(case.get("name") or "case")}
        if mode == "stdio":
            row["stdin"] = str(case.get("stdin") or "")
            row["expected"] = str(case.get("expected_stdout") or "")
        else:
            row["args"] = list(case.get("args") or [])
            row["expected"] = case.get("expected")
        out.append(row)
    limits = problem.get("limits") or {}
    return {
        "mode": mode,
        "function": problem.get("function") or "",
        "seconds": int(limits.get("seconds") or DEFAULT_SECONDS),
        "cases": out,
    }


def run(problem: dict[str, Any], code: str, cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Run code against cases. Never raises for bad user code."""
    mode, detail = sandbox()
    if mode is None:
        return {
            "status": "error",
            "passed": False,
            "results": [],
            "runtime_ms": 0,
            "error": detail,
            "sandbox": None,
        }
    if not isinstance(code, str) or not code.strip():
        return {
            "status": "error",
            "passed": False,
            "results": [],
            "runtime_ms": 0,
            "error": "empty solution",
            "sandbox": mode,
        }
    if len(code) > MAX_CODE:
        return {
            "status": "error",
            "passed": False,
            "results": [],
            "runtime_ms": 0,
            "error": "solution is too large",
            "sandbox": mode,
        }
    if not cases:
        return {
            "status": "error",
            "passed": False,
            "results": [],
            "runtime_ms": 0,
            "error": "no cases",
            "sandbox": mode,
        }

    limits = problem.get("limits") or {}
    seconds = int(limits.get("seconds") or DEFAULT_SECONDS)
    memory_mb = int(limits.get("memory_mb") or DEFAULT_MEMORY_MB)
    total_timeout = max(5.0, seconds * len(cases) + 5.0)

    if not _lock.acquire(blocking=False):
        return {
            "status": "busy",
            "passed": False,
            "results": [],
            "runtime_ms": 0,
            "error": "the judge is busy; try again in a moment",
            "sandbox": mode,
        }
    tmp: Path | None = None
    started = time.monotonic()
    try:
        JUDGE_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
        with contextlib.suppress(OSError):
            os.chmod(JUDGE_DIR, 0o700)
        tmp = Path(tempfile.mkdtemp(prefix="run-", dir=JUDGE_DIR))
        os.chmod(tmp, 0o700)
        _write(tmp / "solution.py", code)
        _write(tmp / "harness.py", HARNESS)
        _write(tmp / "cases.json", json.dumps(_case_payload(problem, cases), ensure_ascii=False))

        exe, _ = _python_paths()
        if mode == "bwrap":
            cmd = [
                *_bwrap_base(),
                "--bind",
                str(tmp),
                "/work",
                "--chdir",
                "/work",
                "--",
                exe,
                "-I",
                "-B",
                "harness.py",
            ]
        else:
            cmd = ["unshare", "-Urn", "--", exe, "-I", "-B", "harness.py"]

        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp),
            "TMPDIR": str(tmp),
            "LANG": "C.UTF-8",
            "PYTHONIOENCODING": "utf-8",
        }
        cpu_seconds = max(2, math.ceil(seconds * len(cases)) + 2)
        proc = subprocess.Popen(
            cmd,
            cwd=tmp,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            preexec_fn=_limits(memory_mb, cpu_seconds),
            close_fds=True,
        )
        try:
            proc.communicate(timeout=total_timeout)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(OSError):
                os.killpg(proc.pid, 9)
            proc.communicate()
            return {
                "status": "timeout",
                "passed": False,
                "results": [],
                "runtime_ms": int((time.monotonic() - started) * 1000),
                "error": "time limit exceeded",
                "sandbox": mode,
            }

        runtime_ms = int((time.monotonic() - started) * 1000)
        result_file = tmp / "result.json"
        try:
            if result_file.stat().st_size > MAX_STREAM * 4:
                raise ValueError("result too large")
            data = json.loads(result_file.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError):
            return {
                "status": "error",
                "passed": False,
                "results": [],
                "runtime_ms": runtime_ms,
                "error": "judge produced no result",
                "sandbox": mode,
            }
        results = data.get("results") or []
        all_passed = bool(results) and all(r.get("passed") for r in results)
        timed_out = any(r.get("error") == "timeout" for r in results)
        status = "pass" if all_passed else ("timeout" if timed_out else "fail")
        return {
            "status": status,
            "passed": all_passed,
            "results": results,
            "runtime_ms": runtime_ms,
            "stdout": (data.get("stdout") or "")[-8192:],
            "stderr": (data.get("stderr") or "")[-8192:],
            "sandbox": mode,
        }
    except Exception as exc:  # pragma: no cover - defensive
        return {
            "status": "error",
            "passed": False,
            "results": [],
            "runtime_ms": int((time.monotonic() - started) * 1000),
            "error": f"judge failed: {type(exc).__name__}",
            "sandbox": mode,
        }
    finally:
        if tmp is not None:
            shutil.rmtree(tmp, ignore_errors=True)
        _lock.release()
