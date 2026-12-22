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
    service = (Path(__file__).resolve().parents[1] / "fixtures/http_service/original.py").resolve()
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

    seeded_original, seeded_repeat, seeded_candidate, blocked, unready = (
        root / name for name in ("seeded original", "seeded repeat", "seeded candidate", "blocked", "unready")
    )
    for directory in (seeded_original, seeded_repeat, seeded_candidate, blocked, unready):
        directory.mkdir()
    seed_root = root / "snapshot nguồn"
    (seed_root / "state").mkdir(parents=True)
    (seed_root / "state/start.txt").write_text("7")
    payload = bytes(range(256)) * 17
    (seed_root / "bytes.bin").write_bytes(payload)
    seed = root / "seed.json"

    def write_seed(*files):
        seed.write_text(json.dumps({"root": str(seed_root), "files": files}), encoding="utf-8")

    write_seed("state/start.txt", "bytes.bin")
    seeded = root / "seeded.tac"
    opts = ("--seed", seed, "--ready-path", "/ready")
    assert run("record-http-app", str(free_port()), manifest, seeded, "3000", "5000",
               seeded_original, seeded_repeat, *opts, python, service, "{port}") == "record-http passed 2 cases\n"
    assert run("replay-http-app", str(free_port()), seeded, "3000", "5000",
               seeded_candidate, *opts, candidate, "{port}") == "replay-http passed 2 cases\n"
    for directory in (seeded_original, seeded_repeat, seeded_candidate):
        assert (directory / "readiness.probes").read_text() == "3"
        assert (directory / "counter.txt").read_text() == "9"
        assert (directory / "bytes.bin").read_bytes() == payload
    assert (seed_root / "state/start.txt").read_text() == "7"
    print("PASS shared UTF-8 snapshot path, nested and binary seed files, and 503/503/200 readiness")

    assert "already exists" in run("record-http-app", str(free_port()), manifest, seeded, "500", "500",
                                   blocked, seeded_repeat, *opts, python, service, "{port}", code=2)
    assert not list(blocked.iterdir())
    before = seeded.read_bytes()
    assert "readiness timed out" in run("replay-http-app", str(free_port()), seeded, "3000", "1000",
                                        unready, "--seed", seed, "--ready-path", "/unready",
                                        python, service, "{port}", code=2)
    assert (unready / "descendant.started").exists()
    assert not (unready / "counter.txt").exists()
    assert seeded.read_bytes() == before

    write_seed("../cases.json")
    assert "invalid HTTP seed path" in run("replay-http-app", str(free_port()), seeded, "500", "500",
                                           blocked, "--seed", seed, candidate, "{port}", code=2)
    write_seed("state/start.txt", "state/start.txt")
    assert "duplicate HTTP seed path" in run("replay-http-app", str(free_port()), seeded, "500", "500",
                                             blocked, "--seed", seed, candidate, "{port}", code=2)
    assert not list(blocked.iterdir())
    print("PASS preflight before either sweep, readiness timeout, traversal and duplicate rejection")

    try:
        (seed_root / "outside").symlink_to(manifest)
    except OSError as error:
        if sys.platform != "win32" or getattr(error, "winerror", None) != 1314:
            raise
        print("SKIP symlink cases: Windows process lacks symlink creation privilege")
    else:
        write_seed("outside")
        assert "outside the root" in run("replay-http-app", str(free_port()), seeded, "500", "500",
                                         blocked, "--seed", seed, candidate, "{port}", code=2)
        (blocked / "state").symlink_to(seed_root / "state", target_is_directory=True)
        write_seed("state/start.txt")
        assert "outside the workspace" in run("replay-http-app", str(free_port()), seeded, "500", "500",
                                              blocked, "--seed", seed, candidate, "{port}", code=2)
        assert "distinct workspaces" in run("record-http-app", str(free_port()), manifest, seeded, "500", "500",
                                            seed_root / "state", blocked / "state",
                                            python, service, "{port}", code=2)
        print("PASS source and destination symlink escapes and workspace alias rejected")


if __name__ == "__main__":
    main()
