"""Exercise ordered HTTP response bindings with an independent Tigr server."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import subprocess
import sys
from threading import Thread
from urllib.parse import quote


@contextmanager
def service(mode):
    requests = []
    values = {"token": "", "id": 0, "count": 0}

    class Original(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            requests.append(self.path)
            status = 200
            if self.path == "/open-flow":
                values["count"] += 1
                values["token"] = f'ref{values["count"]} /é?'
                if mode == "dot":
                    values["token"] = ".."
                values["id"] = 18446744073709551615 - values["count"] + 1
                status = 201
                body = {"id": values["id"], "items": [{"a/b~": values["token"]}]}
                if mode == "float":
                    body["id"] = 17.5
                if mode == "missing":
                    body["items"] = []
            elif self.path == f'/read-flow/{quote(values["token"], safe="")}/{values["id"]}?fixed=1':
                body = {"id": values["id"], "token": values["token"], "stage": "read"}
                if mode == "wrong-ref":
                    body["token"] += "wrong"
                if mode == "wrong-status":
                    status = 409
            elif self.path == f'/close-flow/{values["id"]}':
                body = {"state": "closed"}
                if mode == "wrong-value":
                    body["state"] = "active"
            else:
                status = 404
                body = {"unresolved": self.path}
            payload = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(payload)

    with ThreadingHTTPServer(("127.0.0.1", 0), Original) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port, requests
        finally:
            server.shutdown()
            thread.join(5)


def main():
    cli, candidate, root = [Path(arg).resolve() for arg in sys.argv[1:4]]
    root.mkdir()
    spec = root / "cases.json"
    snapshot = root / "flow.tac"
    cwd = root / "candidate-workspace"
    cwd.mkdir()
    cases = [
        {"id": "z-start", "method": "GET", "path": "/open-flow",
         "flow": {"expect_status": 201, "capture": {"token": "/items/0/a~1b~0", "number": "/id"}}},
        {"id": "a-read", "method": "GET", "path": "/read-flow/{{token}}/{{number}}?fixed=1",
         "flow": {"expect_status": 200, "response_refs": {"/token": "token", "/id": "number"}}},
        {"id": "b-close", "method": "GET", "path": "/close-flow/{{number}}", "normalize": "key-order",
         "flow": {"expect_status": 200}},
    ]

    def manifest(items):
        spec.write_text(json.dumps({"cases": items}), encoding="utf-8")

    def run(expected, *args):
        result = subprocess.run([cli, *args], cwd=root, text=True, capture_output=True, timeout=30)
        assert result.returncode == expected, result
        return result.stdout

    def record(port, expected):
        return run(expected, "record-http", str(port), spec, snapshot, "3000")

    with service("original") as (port, requests):
        manifest(cases)
        assert record(port, 0) == "record-http passed 3 cases\n"
        assert requests == [
            "/open-flow", "/read-flow/ref1%20%2F%C3%A9%3F/18446744073709551615?fixed=1",
            "/close-flow/18446744073709551615",
            "/open-flow", "/read-flow/ref2%20%2F%C3%A9%3F/18446744073709551614?fixed=1",
            "/close-flow/18446744073709551614",
        ]
    capture = snapshot.read_bytes()
    assert b"/read-flow/{{token}}/{{number}}?fixed=1" in capture
    assert "ref1 /é?".encode() in capture and b"18446744073709551615" in capture
    spec.unlink()
    with socket.socket() as temporary:
        temporary.bind(("127.0.0.1", 0))
        candidate_port = temporary.getsockname()[1]
    assert run(0, "replay-http-app", str(candidate_port), snapshot, "3000", "5000", cwd,
               candidate, "{port}") == "replay-http passed 3 cases\n"
    assert (cwd / "closed.flag").read_text() == "1"
    print("PASS independent per-sweep bindings, JSON pointer escapes, UTF-8 path encoding, u64 values and standalone Tigr replay")

    for mode, diagnostic, count in [
        ("wrong-ref", "does not match binding token", 2),
        ("wrong-status", "expected flow status 200, got 409", 2),
        ("missing", "flow response pointer", 1),
        ("float", "nonempty string or a 64-bit integer", 1),
        ("dot", "dot path segment", 1),
        ("wrong-value", "b-close body", 3),
    ]:
        with service(mode) as (port, requests):
            observed = run(1, "replay-http", str(port), snapshot, "3000")
            assert diagnostic in observed, (mode, observed)
            assert len(requests) == count
    with service("wrong-ref") as (port, _):
        manifest(cases)
        assert "does not match binding token" in record(port, 1)
    invalid = [
        ([cases[1], cases[0]], "no earlier capture"),
        ([cases[0], dict(cases[1], path="/read-flow/prefix{{token}}")], "whole path segment"),
        ([cases[0], dict(cases[1], path="/read-flow?query={{token}}")], "whole path segment"),
        ([dict(cases[0], flow={"expect_status": 201, "capture": {"token": "/~~01"}})], "pointer escape"),
    ]
    with service("original") as (port, requests):
        for items, diagnostic in invalid:
            manifest(items)
            assert diagnostic in record(port, 2)
        assert not requests
    assert snapshot.read_bytes() == capture
    print("PASS early flow failure, strict unbound fields, invalid template rejection and unchanged recording")


if __name__ == "__main__":
    main()
