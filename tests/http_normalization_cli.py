"""Verify explicit HTTP normalization against owned Python and standalone Tigr services."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import socket
import subprocess
import sys
from threading import Thread


ID_A = b"01234567-89AB-cdef-0123-456789abcdef"
ID_B = b"FEDCBA98-7654-3210-FeDc-Ba9876543210"
PATH = "/uuid?request=01234567-89AB-cdef-0123-456789abcdef"


@contextmanager
def service(mode):
    class Original(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            requests.append(self.path)
            token = ID_A if len(requests) % 2 else ID_B
            status = 200
            header = token
            body = b"request=" + token + b";duplicate=" + token + b";value=7"
            if mode == "binary":
                body += b"\xff"
            if mode == "embedded":
                body = b"prefix_" + token
            if mode == "regressed":
                body = body[:-1] + b"9"
            if mode == "literal":
                body = b"request=[..];duplicate=[..];value=7"
            if mode == "status":
                status = 201
            if mode == "missing-header":
                header = b""
            self.send_response(status)
            if header:
                self.send_header("X-Request-ID", header.decode("ascii"))
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

    requests = []
    with ThreadingHTTPServer(("127.0.0.1", 0), Original) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port, requests
        finally:
            server.shutdown()
            thread.join(5)


def main():
    cli, candidate, root = [Path(value).resolve() for value in sys.argv[1:4]]
    root.mkdir()
    spec = root / "cases.json"
    capture = root / "reference.tac"
    cwd = root / "standalone"
    cwd.mkdir()

    def manifest(mode=None):
        case = {"id": "dynamic", "method": "GET", "path": PATH}
        if mode is not None:
            case["normalize"] = mode
        spec.write_text(json.dumps({"cases": [case]}), encoding="utf-8")

    def run(code, *args):
        proc = subprocess.run([cli, *args], capture_output=True, text=True, cwd=root, timeout=25)
        assert proc.returncode == code, proc
        return proc.stdout

    def record(port, code):
        return run(code, "record-http", str(port), spec, capture, "3000")

    with service("dynamic") as (port, requests):
        manifest("unsupported")
        assert "unknown HTTP case normalizer" in record(port, 2)
        assert not requests
        manifest()
        exact = record(port, 1)
        assert "dynamic header:x-request-id" in exact and "dynamic body 8" in exact
        assert not capture.exists()
        manifest("uuids")
        assert record(port, 0) == "record-http passed 1 cases\n"
        assert requests == [PATH] * 4
    original = capture.read_bytes()
    assert ID_A in original
    spec.unlink()
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        candidate_port = reserved.getsockname()[1]
    assert run(0, "replay-http-app", str(candidate_port), capture, "3000", "5000", cwd,
               candidate, "{port}") == "replay-http passed 1 cases\n"
    print("PASS opt-in UUID matching, exact raw observations and requests, and standalone Tigr replay without the manifest")

    with service("regressed") as (port, _):
        assert run(1, "replay-http", str(port), capture, "3000") == "dynamic body 98\n"
    for mode, mismatch in [("status", "dynamic status -1"), ("missing-header", "dynamic header:x-request-id -1"),
                           ("literal", "dynamic body 8")]:
        with service(mode) as (port, _):
            assert run(1, "replay-http", str(port), capture, "3000") == mismatch + "\n"

    manifest("uuids")
    for mode, offset in [("binary", 8), ("embedded", 7)]:
        with service(mode) as (port, _):
            assert record(port, 1) == f"dynamic body {offset}\n"
    assert capture.read_bytes() == original
    print("PASS true response mismatches, UUIDs embedded in identifiers, literal markers, binary integrity and atomic recording")


if __name__ == "__main__":
    main()
