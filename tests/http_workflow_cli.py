"""Verify native recorded HTTP suites against owned original and candidate peers."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import subprocess
import sys
from threading import Event, Thread
import time


BODY = bytes(range(256)) * 81 + b"\x00\xffTigr"


@contextmanager
def service(mode):
    class Fixture(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_):
            pass

        def do_HEAD(self):
            self.respond()

        def do_POST(self):
            self.respond()

        def respond(self):
            payload = self.rfile.read(int(self.headers.get("content-length", "0")))
            records.append((self.command, self.path, payload, self.headers.get("x-fixture"), self.headers.get("host")))
            if mode == "slow":
                started.set()
                time.sleep(5)
                return
            body = payload + b"!"
            if mode == "regressed" or (mode == "unstable" and len(records) > 1):
                body = payload + b"?"
            self.send_response(200)
            self.send_header("Connection", "close")
            self.send_header("ETag", f'"{mode}-{len(records)}"')
            self.send_header("Content-Type", "Application/JSON; Charset=UTF-8" if mode == "original" else "application/json")
            if mode in ("candidate", "regressed") and self.command != "HEAD":
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                for at in range(0, len(body), 113):
                    chunk = body[at:at + 113]
                    self.wfile.write(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
                self.wfile.write(b"0\r\n\r\n")
            else:
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)

    records = []
    started = Event()
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as listener:
        server = Thread(target=listener.serve_forever, daemon=True)
        server.start()
        try:
            yield listener.server_port, records, started
        finally:
            listener.shutdown()
            server.join(5)


def main():
    cli, root = [Path(value).resolve() for value in sys.argv[1:3]]
    root.mkdir(exist_ok=True)
    manifest = root / "cases.json"
    recording = root / "reference.tac"
    cases = [
        {"id": "echo", "method": "POST", "path": "/echo?view=raw",
         "headers": {"X-Fixture": "Tigr", "Host": "local-fixture"}, "body": list(BODY)},
        {"id": "head", "method": "HEAD", "path": "/check"},
    ]
    manifest.write_text(json.dumps({"cases": cases}), encoding="utf-8")

    def toolkit(args, code):
        run = subprocess.run([cli, *args], cwd=root, capture_output=True, text=True, timeout=20)
        assert run.returncode == code, run
        return run.stdout

    def record(port, destination, code, timeout=4500):
        return toolkit(["record-http", str(port), manifest, destination, str(timeout)], code)

    def replay(port, code, timeout=4500, source=recording):
        return toolkit(["replay-http", str(port), source, str(timeout)], code)

    with service("original") as (port, actual, _):
        assert record(port, recording, 0) == "record-http passed 2 cases\n"
        assert actual == [
            ("POST", "/echo?view=raw", BODY, "Tigr", "local-fixture"),
            ("HEAD", "/check", b"", None, "127.0.0.1"),
        ] * 2

    original = recording.read_bytes()
    manifest.unlink()
    with service("candidate") as (port, actual, _):
        assert replay(port, 0) == "replay-http passed 2 cases\n"
        assert [item[0] for item in actual] == ["POST", "HEAD"]
        assert actual[0][2] == BODY
    with service("regressed") as (port, actual, _):
        assert replay(port, 1) == f"echo body {len(BODY)}\n"
        assert [item[0] for item in actual] == ["POST", "HEAD"]
    assert recording.read_bytes() == original
    print("PASS binary request and framed response replay, HEAD and exact body mismatch")

    sentinel = root / "unstable.tac"
    sentinel.write_bytes(b"preserve")
    manifest.write_text(json.dumps({"cases": cases[:1]}), encoding="utf-8")
    with service("unstable") as (port, actual, _):
        assert record(port, sentinel, 1) == f"echo body {len(BODY)}\n"
        assert len(actual) == 2
    assert sentinel.read_bytes() == b"preserve"

    with service("slow") as (port, _, started):
        start = time.monotonic()
        failed = root / "timed.tac"
        assert "original echo timeout" in record(port, failed, 2, 1500)
        assert started.is_set() and time.monotonic() - start < 4
        assert not failed.exists()
    with socket.socket() as bound:
        bound.bind(("127.0.0.1", 0))
        assert "echo" in replay(bound.getsockname()[1], 2, 1500)

    invalid = root / "invalid.tac"
    invalid.write_bytes(b"not an HTTP recording")
    with service("candidate") as (port, actual, _):
        replay(port, 2, source=invalid)
        cases[0]["headers"]["Connection"] = "keep-alive"
        manifest.write_text(json.dumps({"cases": cases}), encoding="utf-8")
        record(port, invalid, 2)
        assert not actual and invalid.read_bytes() == b"not an HTTP recording"
    print("PASS unstable baseline, network failure, timeout, input validation and atomic publication")


if __name__ == "__main__":
    main()
