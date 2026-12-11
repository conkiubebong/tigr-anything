"""Exercise Tigr HTTP comparison on complete wire captures from an owned fixture."""

from http.client import HTTPResponse
import io
from pathlib import Path
import socket
import subprocess
import sys
from threading import Thread


BODY = b"\x00\xff\r\nTigr"
REFERENCE = (
    b'HTTP/1.1 200 OK\r\nContent-Type: Application/JSON; Charset="UTF-8"\r\n'
    b"Content-Length: 8\r\nX-Test: one\r\nX-Test: two\r\n"
    b'ETag: "source"\r\nDate: Wed, 01 Jan 2025 00:00:00 GMT\r\n\r\n' + BODY
)
CANDIDATE = (
    b'HTTP/1.1 200 Different reason\r\ncontent-type: application/json\r\n'
    b'Transfer-Encoding: chunked\r\nx-test: one, two\r\netag: "tigr"\r\n'
    b"Server-Timing: processing;dur=10\r\n\r\n"
    b"2;v=yes\r\n" + BODY[:2] + b"\r\n6\r\n" + BODY[2:] + b"\r\n0\r\nX-Trailer: yes\r\n\r\n"
)


def capture(wire):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(5)
        port = listener.getsockname()[1]

        def serve():
            with listener.accept()[0] as client:
                client.settimeout(5)
                request = bytearray()
                while b"\r\n\r\n" not in request:
                    data = client.recv(4096)
                    if not data:
                        break
                    request.extend(data)
                assert request.startswith(b"GET /fixture HTTP/1.1\r\n")
                for at in range(0, len(wire), 7):
                    client.sendall(wire[at:at + 7])

        peer = Thread(target=serve)
        peer.start()
        with socket.create_connection(("127.0.0.1", port), timeout=5) as client:
            client.sendall(b"GET /fixture HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
            transcript = bytearray()
            while block := client.recv(4096):
                transcript.extend(block)
        peer.join(5)
        assert not peer.is_alive()
    assert transcript == wire
    return bytes(transcript)


class CapturedSocket:
    def __init__(self, wire):
        self.buffer = io.BytesIO(wire)

    def makefile(self, *_):
        return self.buffer


def main():
    scratch = Path(sys.argv[1]).resolve()
    command = sys.argv[2:]
    scratch.mkdir(exist_ok=True)
    baseline = scratch / "reference.http"
    target = scratch / "candidate.http"

    def compare(expected, current, code, *options):
        baseline.write_bytes(expected)
        target.write_bytes(current)
        result = subprocess.run([*command, "diff-http", baseline, target, *options],
                                cwd=scratch, capture_output=True, text=True, timeout=15)
        assert result.returncode == code, result
        return result.stdout.splitlines()

    original = capture(REFERENCE)
    port = capture(CANDIDATE)
    for raw in (original, port):
        parsed = HTTPResponse(CapturedSocket(raw))
        parsed.begin()
        assert parsed.status == 200 and parsed.read() == BODY
    assert compare(original, port, 0) == ["HTTP responses match"]
    (scratch / "content-length.http").write_bytes(original)
    (scratch / "chunked.http").write_bytes(port)
    normalized = original.replace(
        b'Application/JSON; Charset="UTF-8"', b'text/plain; Q="100"; Charset="UTF-8"')
    equivalent = port.replace(b"application/json", b"text/plain; charset=utf-8; q=100")
    assert compare(normalized, equivalent, 0)

    changed = port.replace(b"200 Different", b"201 Different").replace(b'etag: "tigr"\r\n', b"")
    changed = changed.replace(b"x-test: one, two", b"x-test: two, one\r\nX-Added: yes")
    changed = changed.replace(b"Tigr", b"Tige")
    assert compare(original, changed, 1) == [
        "status -1", "header:etag -1", "header:x-added -1", "header:x-test -1", "body 7",
    ]
    assert compare(original, port.replace(b"application/json", b"text/plain"), 1) == ["header:content-type -1"]

    close = REFERENCE.replace(b"Content-Length: 8\r\n", b"").replace(b"HTTP/1.1", b"HTTP/1.0")
    assert compare(original, close, 0) == ["HTTP responses match"]
    head = REFERENCE[:-len(BODY)]
    assert compare(head, head.replace(b"Content-Length: 8", b"Content-Length: 9999999"), 0, "--head")
    assert compare(head, head, 2)
    empty = b"HTTP/1.1 204 No Content\r\n\r\n"
    assert compare(empty, empty, 0)
    assert compare(empty, empty + b"x", 2)
    repeated = REFERENCE.replace(b"Content-Length: 8", b"Content-Length: 8\r\ncontent-length: 8")
    assert compare(REFERENCE, repeated, 0)
    for malformed in (
        REFERENCE[:-1], REFERENCE + b"x",
        REFERENCE.replace(b"Content-Length: 8", b"Content-Length: 8, 9"),
        REFERENCE.replace(b"Content-Length: 8", b"Content-Length: 8\r\nTransfer-Encoding: chunked"),
        REFERENCE.replace(b"Content-Length: 8", b"Content-Length: 9223372036854775808"),
        REFERENCE.replace(b"X-Test: one", b"X-Test: bad\x00value"),
        REFERENCE.replace(b"X-Test: one", b"X Test: one"),
        CANDIDATE.replace(b"Transfer-Encoding: chunked", b"Transfer-Encoding: gzip"),
        CANDIDATE.replace(b"6\r\n", b"z\r\n"),
        CANDIDATE.replace(b"6\r\n", b"100001\r\n"),
        CANDIDATE[:-1],
    ):
        compare(REFERENCE, malformed, 2)
    print("PASS local HTTP captures, binary body, status, compared headers, chunking, HEAD and invalid frames")


if __name__ == "__main__":
    main()
