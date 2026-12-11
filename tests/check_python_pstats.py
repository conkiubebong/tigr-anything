"""Compare Tigr's reported function and caller metrics with CPython pstats."""

import json
from pathlib import Path
import pstats
import sys


def close(actual, expected):
    assert tuple(actual[:2]) == expected[:2], (actual, expected)
    assert all(
        abs(a - round(e * 1e9)) <= 1 for a, e in zip(actual[2:], expected[2:])
    ), (actual, expected)


def main():
    filename, log, *oracles = sys.argv[1:]
    profile = pstats.Stats(filename).stats
    units = {name: values for (_, _, name), values in profile.items()}
    count = {"function": 0, "edge": 0}
    for line in Path(log).read_text(encoding="utf-8-sig").splitlines():
        row = line.split()
        if not row or row[0] not in count:
            continue
        count[row[0]] += 1
        if row[0] == "function":
            primitive, calls, own, total, _ = units[row[1]]
            close(list(map(int, row[2:])), (calls, primitive, own, total))
        else:
            callers = units[row[1]][4]
            expected = next(value for (_, _, name), value in callers.items() if name == row[2])
            close(list(map(int, row[3:])), expected)
    assert count == {"function": 3, "edge": 4}, count
    print("PASS three function rows and four caller edges match CPython pstats")
    if oracles:
        upstream = json.loads(Path(oracles[0]).read_text(encoding="utf-8-sig"))
        upstream_top = max(upstream["hot"], key=lambda function: function["self_ms"])
        assert upstream_top["name"] == "hot_loop" and upstream_top["file"] == "payload.py"
        assert upstream_top["calls"] == 2 and upstream_top["exported"]
        assert any(
            caller["name"] == "workload" and caller["calls"] == 2
            for caller in upstream_top["callers"]
        )
        assert "Hot and exported" in upstream_top["advice"]
        assert "PASS measured candidate hot_loop ranks first" in Path(log).read_text(encoding="utf-8-sig")
        print("PASS Rust Anything identifies the same hottest function, caller and port candidate")


if __name__ == "__main__":
    main()
