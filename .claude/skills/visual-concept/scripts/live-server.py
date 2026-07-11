#!/usr/bin/env python3
"""live-server.py — Simple live-reload HTTP server for visual concepts.

Usage:
    python3 live-server.py [--port PORT] [--dir DIRECTORY]

Starts an HTTP server and injects a small script into every .html response
that polls the server for file changes and auto-refreshes the page.

If watchdog is installed, it uses filesystem notifications for instant
reload. Falls back to a 2-second polling interval.

Dependencies:
    - Python 3.8+ (stdlib only unless watchdog is available)
    - Optional: `pip install watchdog` for instant file watching
"""

import argparse
import http.server
import json
import os
import socket
import sys
import time
import uuid

# ── Try to use watchdog for instant reload ─────────────────────────────────
try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler

    HAS_WATCHDOG = True
except ImportError:
    HAS_WATCHDOG = False


PORT = 0       # will be assigned by OS
DIRECTORY = "."  # serve from current dir (concept folder)
_FILE_MTIMES: dict[str, float] = {}
_CLIENT_TOKENS: dict[str, float] = {}  # token → timestamp


# ── Inject auto-refresh script into HTML responses ──────────────────────────
INJECT_SCRIPT = """
<!-- live-server: auto-reload -->
<script>
  (function() {
    var token = '%(TOKEN)s';
    var pollMs = %(POLL_MS)d;
    function check() {
      fetch('/__live_server__/ping?token=' + token)
        .then(function(r) { return r.json(); })
        .then(function(d) {
          if (d.reload) { location.reload(); }
        })
        .catch(function() { /* server not ready yet */ });
    }
    setInterval(check, pollMs);
  })();
</script>
"""


class LiveServerHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP handler that injects live-reload script into HTML pages."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_GET(self):
        # ── Special endpoint for reload polling ──
        if self.path.startswith("/__live_server__/ping"):
            token = self._get_param("token")
            if token in _CLIENT_TOKENS:
                _CLIENT_TOKENS[token] = time.time()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(json.dumps({"reload": False}).encode())
            return

        # ── Special endpoint for triggering reload ──
        if self.path.startswith("/__live_server__/reload"):
            for t in _CLIENT_TOKENS:
                _CLIENT_TOKENS[t] = 0  # force reload
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True}).encode())
            return

        # ── Normal file serving ──
        super().do_GET()

    def send_head(self):
        path = self.translate_path(self.path)
        # Check if this is an HTML file
        is_html = (
            self.path.endswith(".html")
            or self.path.endswith(".htm")
            or self.path == "/"
        )

        # Get the standard response
        content_type = self.guess_type(path)
        try:
            with open(path, "rb") as f:
                data = f.read()
        except (FileNotFoundError, IsADirectoryError):
            return super().send_head()

        if is_html:
            # Inject the live-reload script before </body>
            script = INJECT_SCRIPT % {
                "TOKEN": str(uuid.uuid4()),
                "POLL_MS": 500 if HAS_WATCHDOG else 2000,
            }
            data = data.replace(b"</body>", script.encode() + b"</body>")

        self.send_response(200)
        self.send_header("Content-Type", content_type or "text/html")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.end_headers()
        return data

    def _get_param(self, name):
        from urllib.parse import urlparse, parse_qs
        qs = parse_qs(urlparse(self.path).query)
        vals = qs.get(name, [])
        return vals[0] if vals else None

    def log_message(self, format, *args):
        """Suppress default logging for ping endpoints."""
        if "__live_server__" not in str(args[0]):
            super().log_message(format, *args)


# ── Watchdog-based file watcher (instant reload) ──────────────────────────
if HAS_WATCHDOG:

    class ChangeHandler(FileSystemEventHandler):
        def on_modified(self, event):
            if event.src_path.endswith(".html"):
                # Trigger reload on all connected clients
                for t in list(_CLIENT_TOKENS.keys()):
                    _CLIENT_TOKENS[t] = 0  # force reload next poll

    def start_watcher(directory):
        event_handler = ChangeHandler()
        observer = Observer()
        observer.schedule(event_handler, directory, recursive=True)
        observer.start()
        return observer


def find_free_port():
    """Ask the OS for a free port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def main():
    global PORT, DIRECTORY

    parser = argparse.ArgumentParser(description="Live-reload HTTP server for visual concepts")
    parser.add_argument("--port", type=int, default=0, help="Port (0 = OS-assigned)")
    parser.add_argument("--dir", type=str, default=".", help="Directory to serve")
    args = parser.parse_args()

    PORT = args.port or find_free_port()
    DIRECTORY = os.path.abspath(args.dir)

    if not os.path.isdir(DIRECTORY):
        print(f"Error: directory '{DIRECTORY}' does not exist")
        sys.exit(1)

    server = http.server.HTTPServer(("0.0.0.0", PORT), LiveServerHandler)

    print(f"")
    print(f"  ╔═══════════════════════════════════════════════╗")
    print(f"  ║  Visual Concept — Live Server                 ║")
    print(f"  ╠═══════════════════════════════════════════════╣")
    print(f"  ║  URL:  http://localhost:{PORT}/                  ║")
    print(f"  ║  Dir:  {DIRECTORY}  ║")
    if HAS_WATCHDOG:
        print(f"  ║  Mode: Instant reload (watchdog)               ║")
    else:
        print(f"  ║  Mode: Poll every 2s (install watchdog          ║")
        print(f"  ║        for instant reload)                      ║")
    print(f"  ║  Stop: Ctrl+C                                    ║")
    print(f"  ╚═══════════════════════════════════════════════╝")
    print(f"")

    if HAS_WATCHDOG:
        watcher = start_watcher(DIRECTORY)
        print(f"  Watching for file changes...")
        print(f"")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print(f"\n  Shutting down...")
        server.shutdown()
        if HAS_WATCHDOG:
            watcher.stop()
            watcher.join()
        print(f"  Done.")


if __name__ == "__main__":
    main()
