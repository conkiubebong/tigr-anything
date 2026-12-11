"""Verify structural HTTP JSON comparison against a standalone Tigr executable."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import subprocess
import sys
from threading import Thread


OBJECTS = [
    '{"meta":{"ok":true,"name":"café"},"values":[1,null,{"a":2,"b":3}]}'.encode(),
    b'{\n "values" : [1,null,{"b":3, "a":2}], "meta":{"name":"caf\\u00e9","ok":true}}\r\n',
]
RECORDS = [
    b'begin\n{"y":false,"x":[1,2]}\n[{"q":2,"p":1}]\nend\n',
    b'begin\n { "x":[1,2], "y":false } \n[ { "p":1, "q":2 } ]\nend\n',
]


@contextmanager
def service(responses):
    requests = []

    class Original(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            index = requests.count(self.path)
            requests.append(self.path)
            body = responses[self.path][index % len(responses[self.path])]
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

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
    manifest = root / "cases.json"
    recording = root / "reference.tac"
    cwd = root / "standalone"
    cwd.mkdir()

    def write_manifest(*cases):
        manifest.write_text(json.dumps({"cases": cases}), encoding="utf-8")

    def run(code, *args):
        result = subprocess.run([cli, *args], capture_output=True, text=True, cwd=root, timeout=25)
        assert result.returncode == code, result
        return result.stdout

    def record(port, code):
        return run(code, "record-http", str(port), manifest, recording, "3000")

    document = {"id": "document", "method": "GET", "path": "/document"}
    records = {"id": "records", "method": "GET", "path": "/records", "normalize": "json"}
    responses = {"/document": OBJECTS, "/records": RECORDS}
    with service(responses) as (port, requests):
        write_manifest(document)
        assert "document body" in record(port, 1)
        document["normalize"] = "key-order"
        write_manifest(document, records)
        assert record(port, 0) == "record-http passed 2 cases\n"
        assert requests == ["/document"] * 2 + ["/document", "/records"] * 2
    saved = recording.read_bytes()
    assert OBJECTS[0] in saved and RECORDS[0] in saved
    manifest.unlink()
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        port = reserved.getsockname()[1]
    assert run(0, "replay-http-app", str(port), recording, "3000", "5000", cwd,
               candidate, "{port}") == "replay-http passed 2 cases\n"
    print("PASS nested JSON and line-delimited records, escaped strings, raw capture and standalone Tigr replay")

    variants = [
        (OBJECTS[0].replace(b"[1,null,", b"[null,1,"), RECORDS[0], "document body"),
        (OBJECTS[0].replace(b"[1,null,", b"[1.0,null,"), RECORDS[0], "document body"),
        (OBJECTS[0].replace(b'"ok":true', b'"ok":false'), RECORDS[0], "document body"),
        (OBJECTS[0], RECORDS[0].replace(b"end", b"other"), "records body"),
        (OBJECTS[0], RECORDS[0].replace(b"}\n[", b"}\n\n["), "records body"),
        (OBJECTS[0] + b"\xff", RECORDS[0], "document body"),
    ]
    for body, lines, channel in variants:
        with service({"/document": [body], "/records": [lines]}) as (port, _):
            assert channel in run(1, "replay-http", str(port), recording, "3000")
    write_manifest(document)
    with service({"/document": [b'{"nested":{"x":1,"x":2},"y":0}', b'{"y":0,"nested":{"x":1,"x":2}}']}) as (port, _):
        assert "document body" in record(port, 1)
    assert recording.read_bytes() == saved
    print("PASS strict array order, number tokens, changed values, line framing, duplicate keys and binary integrity")


if __name__ == "__main__":
    main()
