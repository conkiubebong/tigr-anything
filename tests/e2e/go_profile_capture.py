"""Run the native Go profiler and verify its outputs and process lifecycle."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


def main():
    cli, go, scratch = [Path(value).resolve() for value in sys.argv[1:4]]
    goos = sys.argv[4]
    root = scratch / "Go source project"
    fixture = Path(__file__).resolve().parents[1] / "fixtures/go_profile"
    shutil.copytree(fixture, root)
    inventory = ["--target", goos, "amd64", "hot/hot.go", "hot/hot_test.go", "hot/capture_test.go"]
    workload = ["./hot", "-run=^$", "-bench=^BenchmarkWork$", "-benchtime=500ms"]
    suffix = ".test.exe" if goos == "windows" else ".test"

    def capture(profile, test_args, timeout_ms=90000, executable=go, env=None):
        return subprocess.run(
            [cli, "profile-go", executable, root, profile, str(timeout_ms), *inventory, "--", *test_args],
            cwd=scratch, env=env, capture_output=True, timeout=100,
        )

    stats = scratch / "collected.pprof"
    observed = capture(stats, workload)
    assert observed.returncode == 0, observed
    measured = json.loads(observed.stdout)
    assert measured["candidates"][0]["symbol"] == "example.org/profile/hot.Mix"
    binary = Path(str(stats) + suffix)
    assert stats.stat().st_size > 0 and binary.stat().st_size > 0

    raw = scratch / "collected.raw"
    raw.write_bytes(subprocess.check_output([go, "tool", "pprof", "-raw", stats], cwd=scratch, timeout=30))
    saved = subprocess.check_output([cli, "rank-go-profile", root, raw, *inventory], cwd=scratch, timeout=10)
    assert json.loads(saved) == measured
    report_file = scratch / "collected.json"
    report_file.write_bytes(observed.stdout)
    top = scratch / "top.txt"
    tree = scratch / "tree.txt"
    options = ["-unit=nanoseconds", "-nodecount=0", "-nodefraction=0", "-edgefraction=0"]
    top.write_bytes(subprocess.check_output([go, "tool", "pprof", "-top", *options, stats], cwd=scratch, timeout=30))
    tree.write_bytes(subprocess.check_output([go, "tool", "pprof", "-tree", *options, stats], cwd=scratch, timeout=30))
    subprocess.run([sys.executable, Path(__file__).with_name("check_go_profile.py"), report_file, top, tree], check=True)

    original = stats.read_bytes()
    original_binary = binary.read_bytes()
    exists = capture(stats, workload)
    assert exists.returncode == 2 and b"new profile and test binary" in exists.stdout
    assert stats.read_bytes() == original and binary.read_bytes() == original_binary
    occupied = scratch / "occupied.pprof"
    occupied_binary = Path(str(occupied) + suffix)
    occupied_binary.write_bytes(b"preserve pre-existing binary")
    conflict = capture(occupied, workload)
    assert conflict.returncode == 2 and not occupied.exists()
    assert occupied_binary.read_bytes() == b"preserve pre-existing binary"

    missing = capture(scratch / "launch.pprof", workload, executable=scratch / "missing-go")
    assert missing.returncode == 2 and b"go test launch" in missing.stdout
    failed = capture(scratch / "failure.pprof", ["./missing-package"])
    assert failed.returncode == 2 and b"go test exited" in failed.stdout
    for flag in ("-cpuprofile=override", "--test.outputdir=override", "-args", "--"):
        invalid = scratch / "invalid.pprof"
        failure = capture(invalid, [*workload, flag])
        assert failure.returncode == 2 and b"controls the output" in failure.stdout
        assert not invalid.exists() and not Path(str(invalid) + suffix).exists()
    no_sample = capture(scratch / "no-samples.pprof", ["./hot", "-run=^$"])
    assert no_sample.returncode == 2, no_sample
    print("PASS profile collection, exact saved-profile parity, path preservation and failure handling")

    marker = scratch / "timeout-marker"
    env = {**os.environ, "TIGR_GO_PROFILE_TEST_MARKER": str(marker)}
    timed = capture(scratch / "timeout.pprof", ["./hot", "-run=^TestProfileDelay$"], timeout_ms=2800, env=env)
    assert timed.returncode == 2 and b"go test timeout" in timed.stdout, timed
    assert marker.with_suffix(".started").exists()
    time.sleep(5.1)
    assert not marker.with_suffix(".finished").exists()
    print("PASS timeout terminates the Go test binary before it can finish")


if __name__ == "__main__":
    main()
