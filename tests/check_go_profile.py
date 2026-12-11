"""Compare the Tigr Go profile report with Go's flat, cumulative and caller reports."""

import json
from pathlib import Path
import re
import sys


def ns(value):
    return int(value.removesuffix("ns"))


def main():
    report_path, top_path, tree_path = map(Path, sys.argv[1:])
    result = json.loads(report_path.read_text(encoding="utf-8-sig"))
    top = top_path.read_text(encoding="utf-8-sig")
    tree = tree_path.read_text(encoding="utf-8-sig")
    assert result["schema"] == "tigr-anything/go-cpu-profile@1"
    assert result["sampleNs"] == int(re.search(r"Total samples = (\d+)ns", top)[1])
    expected = {}
    for line in top.splitlines():
        fields = line.split()
        if len(fields) == 6 and fields[-1].startswith("example.org/profile/hot."):
            expected[fields[-1]] = (ns(fields[0]), ns(fields[3]))
    actual = {row["symbol"]: row for row in result["hotspots"]}
    assert set(expected) == set(actual) and len(actual) == 3
    assert sum(flat for flat, _ in expected.values()) == result["projectSelfNs"]
    for name, (flat, cumulative) in expected.items():
        assert actual[name]["selfNs"] == flat and actual[name]["totalNs"] == cumulative
    mix = "example.org/profile/hot.Mix"
    work = "example.org/profile/hot.Work"
    bench = "example.org/profile/hot.BenchmarkWork"
    assert result["candidates"][0]["symbol"] == mix
    for target, caller in ((mix, work), (work, bench)):
        matches = [block for block in re.split(r"^-+\+-+$", tree, flags=re.M) if "| " + target + "\n" in block]
        assert len(matches) == 1
        time = re.search(r"(\d+)ns\s+[\d.]+% \|\s+" + re.escape(caller) + "\n", matches[0])
        assert time and actual[target]["callers"][0]["symbol"] == caller
        assert actual[target]["callers"][0]["totalNs"] == int(time[1])
    print("PASS Go pprof total, 3 flat/cumulative function rows, 2 caller edges and top port candidate")


if __name__ == "__main__":
    main()
