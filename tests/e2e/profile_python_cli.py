"""Verify profile-python through the native CLI against CPython pstats."""

import json
from pathlib import Path
import pstats
import shutil
import subprocess
import sys


def metrics_match(actual, expected):
    calls, primitive, own, total = expected
    assert actual["calls"] == calls and actual["primitiveCalls"] == primitive
    assert abs(actual["selfNs"] - round(own * 1e9)) <= 1
    assert abs(actual["cumulativeNs"] - round(total * 1e9)) <= 1


def main():
    cli, python, scratch = [Path(arg).resolve() for arg in sys.argv[1:4]]
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "python_profile"
    root = scratch / "Python source project"
    shutil.copytree(fixture, root)
    inventory = ["--entry", "bench.py", "bench.py", "payload.py"]
    script = str(root / "bench.py")

    def run(path, workload, timeout="10000", executable=python, inputs=inventory):
        return subprocess.run(
            [cli, "profile-python", executable, root, path, timeout, *inputs, *workload],
            cwd=root, text=True, encoding="utf-8", capture_output=True, timeout=20,
        )

    path = root / "baseline.pstats"
    result = run(path, ["--", script, "250000"])
    assert result.returncode == 0, result
    report = json.loads(result.stdout)
    assert report["schema"] == "tigr-anything/python-profile@1"
    assert report["candidates"][0]["file"] == "payload.py"
    assert report["candidates"][0]["name"] == "hot_loop"

    stats = pstats.Stats(str(path)).stats
    actual = {(row["file"], row["line"], row["name"]): row for row in report["hotspots"]}
    matches = 0
    matching_edges = 0
    for (file, line, name), (primitive, calls, own, total, callers) in stats.items():
        key = (Path(file).name, line, name)
        if key not in actual:
            continue
        row = actual[key]
        matches += 1
        metrics_match(row["metrics"], (calls, primitive, own, total))
        assert len(row["callers"]) == len(callers)
        for edge in row["callers"]:
            metrics_match(edge["metrics"], callers[edge["file"], edge["line"], edge["name"]])
            matching_edges += 1
    assert matches == report["matchedFunctions"] == len(actual)
    assert matches >= 5 and matching_edges >= 4
    print(f"PASS JSON matches CPython pstats for {matches} functions and {matching_edges} caller edges")

    original = path.read_bytes()
    collision = run(path, ["--", script, "250000"])
    assert collision.returncode == 2 and "profile_create" in collision.stdout
    assert path.read_bytes() == original
    failed = run(root / "failure.pstats", ["--", script, "--fail"])
    assert failed.returncode == 2 and "workload exited 7" in failed.stdout
    elapsed = run(root / "timeout.pstats", ["--", script, "--hang"], timeout="1000")
    assert elapsed.returncode == 2 and "profile-python timeout" in elapsed.stdout
    missing = run(root / "missing.pstats", ["--", script, "250000"], executable=root / "missing.exe")
    assert missing.returncode == 2 and "profile-python launch" in missing.stdout
    bad_input = run(root / "invalid.pstats", [], timeout="0")
    assert bad_input.returncode == 2 and not (root / "invalid.pstats").exists()
    no_workload = run(root / "no-workload.pstats", ["--"])
    assert no_workload.returncode == 2 and not (root / "no-workload.pstats").exists()
    (root / "other.py").write_text("def untouched():\n    return 1\n", encoding="utf-8")
    no_attribution = run(root / "no-match.pstats", ["--", script, "250000"], inputs=["other.py"])
    assert no_attribution.returncode == 2 and "no functions" in no_attribution.stdout
    print("PASS no overwrite, workload exit, timeout, missing interpreter, invalid inputs and unmatched inventory")

    module = run(root / "module.pstats", ["--", "-m", "bench", "250000"])
    assert module.returncode == 0, module
    assert json.loads(module.stdout)["candidates"][0]["name"] == "hot_loop"
    analysis = subprocess.check_output([cli, "analyze-python", root, *inventory], cwd=root, text=True, timeout=10)
    assert "entry bench.py" in analysis and "payload.py" in analysis
    print("PASS module workload and existing analyze-python command")

    if len(sys.argv) == 5:
        upstream = json.loads(Path(sys.argv[4]).read_text(encoding="utf-8-sig"))
        top = max(upstream["hot"], key=lambda row: row["self_ms"])
        assert (top["file"], top["name"], top["calls"]) == ("payload.py", "hot_loop", 2)
        assert report["candidates"][0]["metrics"]["calls"] == top["calls"]
        assert any(edge["name"] == "workload" and edge["metrics"]["calls"] == 2
                   for edge in report["candidates"][0]["callers"])
        assert any(edge["name"] == "workload" and edge["calls"] == 2 for edge in top["callers"])
        print("PASS same top function, call count and workload caller as Rust Anything 5.3.1")


if __name__ == "__main__":
    main()
