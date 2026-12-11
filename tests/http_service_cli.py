"""Verify HTTP service launch, separate run state, and complete tree cleanup."""

import json
from pathlib import Path
import socket
import subprocess
import sys
import time


def free_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def main():
    cli, candidate, root = [Path(value).resolve() for value in sys.argv[1:4]]
    root.mkdir(exist_ok=True)
    service = (Path(__file__).parent / "fixtures/http_service/original.py").resolve()
    python = Path(sys.executable).resolve()
    original_dir = root / "original state"
    repeat_dir = root / "repeat state"
    candidate_dir = root / "candidate state"
    for directory in (original_dir, repeat_dir, candidate_dir):
        directory.mkdir(exist_ok=True)
    manifest = root / "cases.json"
    manifest.write_text(json.dumps({"cases": [
        {"id": "initial", "method": "GET", "path": "/count"},
        {"id": "next", "method": "GET", "path": "/count"},
    ]}))
    snapshot = root / "reference.tac"

    def run(*args, code=0):
        result = subprocess.run([cli, *args], cwd=root, capture_output=True, text=True, timeout=30)
        assert result.returncode == code, result
        return result.stdout

    port = free_port()
    assert run("record-http-app", str(port), manifest, snapshot, "3000", "5000",
               original_dir, repeat_dir, python, service, "{port}") == "record-http passed 2 cases\n"
    assert all((directory / "counter.txt").read_text() == "2" for directory in (original_dir, repeat_dir))
    assert all((directory / "descendant.started").exists() for directory in (original_dir, repeat_dir))
    with socket.socket() as check:
        assert check.connect_ex(("127.0.0.1", port)) != 0
    candidate_port = free_port()
    assert run("replay-http-app", str(candidate_port), snapshot, "3000", "5000", candidate_dir,
               candidate, "{port}") == "replay-http passed 2 cases\n"
    assert (candidate_dir / "counter.txt").read_text() == "2"
    with socket.socket() as check:
        assert check.connect_ex(("127.0.0.1", candidate_port)) != 0
    timed_dir = root / "timed state"
    timed_repeat = root / "timed repeat state"
    timed_dir.mkdir()
    timed_repeat.mkdir()
    timed_manifest = root / "timeout.json"
    timed_manifest.write_text(json.dumps({"cases": [{"id": "hang", "method": "GET", "path": "/hang"}]}))
    timed_port = free_port()
    assert "original hang timeout" in run("record-http-app", str(timed_port), timed_manifest, snapshot,
                                          "1200", "5000", timed_dir, timed_repeat, python, service, "{port}", code=2)
    assert (timed_dir / "request.started").exists()
    assert (timed_dir / "descendant.started").exists()
    assert not (timed_repeat / "descendant.started").exists()
    with socket.socket() as check:
        assert check.connect_ex(("127.0.0.1", timed_port)) != 0
    time.sleep(6.1)
    for directory in (original_dir, repeat_dir, timed_dir):
        assert not (directory / "descendant.finished").exists()
    assert not (timed_dir / "request.finished").exists()
    print("PASS separate workspaces, standalone Tigr replay and tree cleanup after success and timeout")

    before = snapshot.read_bytes()
    assert "readiness timed out" in run("record-http-app", str(free_port()), manifest, snapshot,
                                        "500", "500", original_dir, repeat_dir, python, service, "idle", code=2)
    assert snapshot.read_bytes() == before
    run("replay-http-app", str(free_port()), snapshot, "500", "2000", candidate_dir, root / "missing.exe", code=2)
    with socket.socket() as existing:
        existing.bind(("127.0.0.1", 0))
        existing.listen()
        busy = str(existing.getsockname()[1])
        assert "already listening" in run("replay-http-app", busy, snapshot, "1000", "1000",
                                         candidate_dir, candidate, "{port}", code=2)
    assert (candidate_dir / "counter.txt").read_text() == "2"
    print("PASS startup timeout, missing executable, occupied port and unchanged recording")


if __name__ == "__main__":
    main()
