"""Opens the ASCII Image Generator interface (web/index.html) in your browser, served from this computer.

Nothing is uploaded anywhere: the page runs in your browser and the images never leave your machine.
"""
import functools
import http.server
import json
import re
import socket
import threading
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

WEB = Path(__file__).resolve().parents[1] / "web"
ALLOWED = {".png", ".gif", ".webp", ".txt"}
MAX_BYTES = 200 * 1024 * 1024


def downloads_dir() -> Path:
    d = Path.home() / "Downloads"
    d.mkdir(parents=True, exist_ok=True)
    return d


def safe_target(name: str) -> Path:
    """A clean file name in Downloads that does not overwrite anything (name, name (2), ...)."""
    name = Path(name or "ascii.png").name
    stem, ext = Path(name).stem, Path(name).suffix.lower()
    if ext not in ALLOWED:
        raise ValueError("file type not allowed")
    stem = re.sub(r"[^A-Za-z0-9 ._-]+", "_", stem).strip(" .") or "ascii"
    target = downloads_dir() / f"{stem}{ext}"
    n = 2
    while target.exists():
        target = downloads_dir() / f"{stem} ({n}){ext}"
        n += 1
    return target


class _Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def log_message(self, *args):
        pass

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/save":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BYTES:
                raise ValueError("empty or too large")
            target = safe_target(parse_qs(url.query).get("name", [""])[0])
            target.write_bytes(self.rfile.read(size))
            body, code = json.dumps({"path": str(target)}).encode(), 200
            print(f"saved {target}")
        except Exception as e:
            body, code = json.dumps({"error": str(e)}).encode(), 400
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _free_port(start=8765):
    for port in range(start, start + 50):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return 0


def run(open_browser=True, port=None):
    port = port or _free_port()
    handler = functools.partial(_Handler, directory=str(WEB))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    url = f"http://127.0.0.1:{server.server_address[1]}/index.html"
    print(f"ASCII Image Generator is running at {url}")
    print(f"Saved files go to {downloads_dir()}. Press Ctrl+C here to stop.")
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
