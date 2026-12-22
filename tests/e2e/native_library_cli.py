"""Exercise saved native library baselines with owned Rust and Tigr harnesses."""

import json
from pathlib import Path
import subprocess
import sys


def verify_library_commands(cli, original, candidate, scratch, env=None):
    def invoke(expected, *args):
        result = subprocess.run(
            [cli, *args], cwd=scratch, env=env, capture_output=True, text=True, encoding="utf-8", timeout=30
        )
        assert result.returncode == expected, (args, result)
        return result.stdout

    def manifest(path, cases):
        (scratch / path).write_text(json.dumps({"cases": cases}), encoding="utf-8")

    cases = [
        {"id": "credit", "arguments": [5, 1, 10]},
        {"id": "negative", "arguments": [0, 0, -(2**63)]},
        {"id": "positive", "arguments": [0, 0, 2**63 - 1]},
        {"id": "empty", "arguments": []},
        {"id": "block", "arguments": [5, 1, -6]},
    ]
    manifest("library.json", cases)
    manifest("library-reverse.json", cases[::-1])
    invoke(0, "record-library", original, "library.json", "library-reference.tal", "4000", "observe")
    baseline_path = scratch / "library-reference.tal"
    baseline = baseline_path.read_bytes()
    assert baseline.startswith(b"TAL1")
    assert "passed 5 cases" in invoke(0, "verify-library", candidate, baseline_path, "4000", "observe")
    diff = invoke(1, "verify-library", candidate, baseline_path, "4000", "regress")
    assert "credit stdout 0" in diff and "negative stderr 9" in diff and "empty stderr 9" in diff

    invoke(0, "record-library", candidate, "library-reverse.json", "library-matching.tal", "4000", "observe")
    invoke(0, "record-library", candidate, "library-reverse.json", "library-regressed.tal", "4000", "regress")
    assert "matched" in invoke(0, "diff-library", baseline_path, "library-matching.tal")
    assert invoke(1, "diff-library", baseline_path, "library-regressed.tal") == diff

    manifest("unstable-one.json", cases[:1])
    unstable = invoke(1, "record-library", original, "unstable-one.json", baseline_path, "4000", "unstable", "marker")
    assert "changed between runs" in unstable and "credit stdout 0" in unstable
    assert (scratch / "marker").read_bytes() == b"first"

    for mode, timeout, note in (("no-footer", "4000", "footer"), ("exit", "4000", "exited 9"),
                                ("wait", "100", "timeout")):
        assert note in invoke(2, "record-library", original, "library.json", baseline_path, timeout, mode)
        assert baseline_path.read_bytes() == baseline
    assert "launch" in invoke(2, "verify-library", str(candidate) + ".absent", baseline_path, "4000", "observe")
    for wrong in ([], [cases[0], cases[0]], [{"id": "bad\nname", "arguments": []}],
                  [{"id": "overflow", "arguments": [2**63]}], [{"id": "underflow", "arguments": [-(2**63) - 1]}],
                  [{"id": "decimal", "arguments": [1.5]}], [{"id": "text", "arguments": ["1"]}]):
        manifest("invalid-library.json", wrong)
        invoke(2, "record-library", original, "invalid-library.json", baseline_path, "4000", "unstable", "should-not-run")
        assert not (scratch / "should-not-run").exists()
        assert baseline_path.read_bytes() == baseline
    for broken in (baseline[:8], baseline + b"tail", b"TAC\x01" + baseline[4:]):
        corrupt = scratch / "invalid.tal"
        corrupt.write_bytes(broken)
        invoke(2, "diff-library", baseline_path, corrupt)
        invoke(2, "verify-library", original, corrupt, "4000", "unstable", "should-not-run")
        assert not (scratch / "should-not-run").exists()
    print("PASS 5 persisted Rust-to-Tigr library calls, saved ordering, exact output differences and atomic publication")


if __name__ == "__main__":
    verify_library_commands(*(Path(argument).resolve() for argument in sys.argv[1:]))
