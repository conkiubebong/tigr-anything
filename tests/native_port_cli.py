"""Exercise the native CLI from record through saved-baseline acceptance."""

import json
from pathlib import Path
import subprocess
import sys


def verify(cli, original, candidate, regressed, capture):
    def command(expected, *args):
        result = subprocess.run([cli, *args], capture_output=True, text=True, encoding="utf-8", timeout=45)
        assert result.returncode == expected, (args, result)
        print(result.stdout.strip())
        return result.stdout

    manifest = Path("cases.json")
    manifest.write_text(json.dumps({"cases": [
        {"id": "small", "argv": ["1"]},
        {"id": "timed", "argv": ["6000000"]},
        {"id": "invalid", "argv": ["x"]},
        {"id": "out-of-domain", "argv": ["10000001"]},
    ]}), encoding="utf-8")
    command(0, "record", original, manifest, "reference.tac", "5000")
    baseline = Path("reference.tac").read_bytes()
    command(0, "replay", candidate, "reference.tac", "5000")
    assert "stdout" in command(1, "replay", regressed, "reference.tac", "5000")
    assert "launch" in command(2, "replay", str(original) + ".missing", "reference.tac", "5000")

    accepted = command(0, "gate", "reference.tac", "timed", original, candidate,
                       "3", "5000", "100000", "100000")
    assert "elapsed-ms pass" in accepted and "cpu_us pass" in accepted
    assert "peak_rss_bytes pass" in command(0, "gate", "reference.tac", "timed", original, original,
                                            "3", "5000", "100000", "0", "100000")
    assert "elapsed-ms regression" in command(1, "gate", "reference.tac", "timed", original, candidate,
                                             "3", "5000", "1")
    assert "candidate-ms" not in command(1, "gate", "reference.tac", "timed", original, regressed,
                                         "3", "5000", "100000")
    assert "original" in command(1, "gate", "reference.tac", "timed", regressed, regressed,
                                 "3", "5000", "100000")
    command(2, "gate", "reference.tac", "missing", original, candidate, "3", "5000", "100000")

    payload = {"cases": [{"id": "bytes", "argv": ["", 'a "quote"', "trailing\\", "🐯"], "stdin": [0, 255, 7]}]}
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    assert "passed 1 cases" in command(0, "record", capture, manifest, "bytes.tac", "5000")
    assert "passed 1 cases" in command(0, "replay", capture, "bytes.tac", "5000")
    binary = Path("bytes.tac").read_bytes()
    assert ('\0a "quote"\0trailing\\\0🐯\0'.encode() + bytes([0, 255, 7])) in binary

    payload["cases"][0]["stdin"] = [256]
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    command(2, "record", original, manifest, "reference.tac", "5000")
    assert Path("reference.tac").read_bytes() == baseline
    print("PASS native CLI record/replay/gate, exact binary stdin and argv, and fail-closed publication")


if __name__ == "__main__":
    verify(*(Path(value).resolve() for value in sys.argv[1:]))
