#!/usr/bin/env python
"""Serve the local OpenCloning web application (FastAPI backend + bundled React frontend).

Run with the bundled Python:
    UGENE\\opencloning\\runtime\\python\\python.exe UGENE\\opencloning\\web\\opencloning_web.py

The server listens on http://127.0.0.1:8000 by default (next free port if 8000 is busy),
opens the default browser, and keeps running in the console window until Ctrl+C.
Environment variables:
    OPENCLONING_WEB_PORT    first port to try (default 8000)
    OPENCLONING_NO_BROWSER  set to 1 to skip opening the browser (tests/headless)
"""

from __future__ import annotations

import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRONTEND = HERE / "frontend"


def _find_free_port(start: int, tries: int = 20) -> int:
    for port in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit(f"No free port found in range {start}-{start + tries - 1}")


def _open_when_ready(url: str, timeout: float = 120.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
                if resp.status == 200:
                    if os.environ.get("OPENCLONING_NO_BROWSER") != "1":
                        try:
                            webbrowser.open(url)
                        except Exception as exc:  # noqa: BLE001
                            print(f"[OpenCloning] Could not open browser automatically: {exc}", flush=True)
                    return
        except Exception:
            time.sleep(0.4)
    print(f"[OpenCloning] Server did not answer in time. Open manually: {url}", flush=True)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    if not (FRONTEND / "index.html").is_file():
        print(f"[OpenCloning] Frontend not found: {FRONTEND / 'index.html'}", file=sys.stderr)
        return 2

    os.chdir(HERE)
    os.environ["SERVE_FRONTEND"] = "1"
    os.environ.setdefault("BACKEND_URL", "/")
    os.environ.setdefault("SHOW_APP_BAR", "true")
    os.environ.setdefault("ENABLE_PLANNOTATE", "false")
    os.environ.setdefault("ENABLE_ASSEMBLER", "false")

    try:
        start_port = int(os.environ.get("OPENCLONING_WEB_PORT", "8000"))
    except ValueError:
        start_port = 8000
    port = _find_free_port(start_port)
    url = f"http://127.0.0.1:{port}/"

    print("=" * 64, flush=True)
    print(" OpenCloning local web app", flush=True)
    print(f" URL: {url}", flush=True)
    print(" Keep this window open while using OpenCloning. Press Ctrl+C to stop.", flush=True)
    print("=" * 64, flush=True)

    threading.Thread(target=_open_when_ready, args=(url,), daemon=True).start()

    import uvicorn

    uvicorn.run(
        "opencloning.main:app",
        host="127.0.0.1",
        port=port,
        log_level="info",
        access_log=False,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
