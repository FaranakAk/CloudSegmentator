"""Serve the IDC MRI Anatomy Explorer locally (standard library only).

Binds to 127.0.0.1 only, picks a free port from 8765 upward, and opens the default browser.
Usage: python tools/serve.py [--port N] [--no-browser]
Stop with Ctrl+C or by closing the window.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import socket
import sys
import threading
import webbrowser
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
                      ".gz": "application/gzip"}

    def guess_type(self, path):  # serve *.json.gz as raw gzip bytes; the page decompresses them
        if str(path).endswith(".gz"):
            return "application/gzip"
        return super().guess_type(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def log_message(self, fmt, *args):  # keep the console quiet apart from errors
        if args and str(args[1])[:1] in "45":
            super().log_message(fmt, *args)


def free_port(start: int) -> int:
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    sys.exit("No free port found between %d and %d" % (start, start + 49))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    if not (APP / "index.html").exists() or not (APP / "data" / "explorer_data.json.gz").exists():
        sys.exit("app/index.html or app/data/explorer_data.json.gz is missing. Run build/build.py first.")
    port = free_port(args.port)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(APP)))
    url = f"http://127.0.0.1:{port}/"
    print(f"IDC MRI Anatomy Explorer is running at {url}")
    print("Keep this window open while you use it. Press Ctrl+C or close the window to stop.")
    if not args.no_browser:
        threading.Timer(0.6, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
