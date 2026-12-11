"""Owned original service and detached descendant for managed HTTP tests."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from pathlib import Path
import subprocess
import sys
import time


class Original(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.path == "/hang":
            Path("request.started").write_text("1")
            time.sleep(6)
            Path("request.finished").write_text("1")
            return
        if self.path in ("/ready", "/unready"):
            probes = Path("readiness.probes")
            count = int(probes.read_text()) + 1 if probes.exists() else 1
            probes.write_text(str(count))
            if self.path == "/ready" and count >= 3:
                Path("ready.flag").write_text("1")
                self.reply(200, b"ready")
            else:
                self.reply(503, b"starting")
            return
        assert self.path == "/count"
        counter = Path("counter.txt")
        seed = Path("state/start.txt")
        if seed.exists() and not Path("ready.flag").exists():
            self.reply(503, b"premature")
            return
        initial = int(seed.read_text()) if seed.exists() else 0
        value = 1 + (int(counter.read_text()) if counter.exists() else initial)
        counter.write_text(str(value))
        self.reply(200, str(value).encode())

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    if sys.argv[1] == "descendant":
        Path("descendant.started").write_text("1")
        time.sleep(6)
        Path("descendant.finished").write_text("1")
    elif sys.argv[1] == "idle":
        time.sleep(15)
    else:
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "descendant"],
                         start_new_session=os.name != "nt")
        deadline = time.monotonic() + 3
        while not Path("descendant.started").exists():
            assert time.monotonic() < deadline
            time.sleep(0.01)
        with HTTPServer(("127.0.0.1", int(sys.argv[1])), Original) as server:
            server.serve_forever()
