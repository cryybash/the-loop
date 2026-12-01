"""The Loop — private course server."""

from __future__ import annotations

import argparse
import threading
import webbrowser

import uvicorn

HOST = "127.0.0.1"
PORT = 8420


def main() -> None:
    ap = argparse.ArgumentParser(description="Run The Loop locally.")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--open", action="store_true", help="open the browser")
    ap.add_argument("--reload", action="store_true", help="auto-reload on edits")
    args = ap.parse_args()

    url = f"http://{HOST}:{args.port}"
    print(f"\n  THE LOOP  ·  {url}")
    print("  private · local · no telemetry · ctrl-c to stop\n")

    if args.open:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    uvicorn.run(
        "app.main:app",
        host=HOST,
        port=args.port,
        reload=args.reload,
        log_level="warning",
    )


if __name__ == "__main__":
    main()
