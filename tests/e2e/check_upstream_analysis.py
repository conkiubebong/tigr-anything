"""Check observable planning parity with Rust Anything on the owned fixture."""

import json
from pathlib import Path
import sys


def read_tigr(path):
    plan = {}
    members = {}
    edges = {}
    starters = None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        words = line.split()
        if not words:
            continue
        if words[0] == "plan":
            key = words[1]
            value = (int(words[2]), words[3], int(words[4]))
            assert plan.setdefault(key, value) == value
        elif words[0] == "members":
            assert members.setdefault(words[1], sorted(words[2:])) == sorted(words[2:])
        elif words[0] == "edges":
            assert edges.setdefault(words[1], sorted(words[2:])) == sorted(words[2:])
        elif words[0] == "starters":
            assert starters is None or starters == words[1:]
            starters = words[1:]
    return plan, members, edges, starters


def main():
    upstream_path, windows_path, linux_path = map(Path, sys.argv[1:])
    upstream = json.loads(upstream_path.read_text(encoding="utf-8-sig"))
    windows = read_tigr(windows_path)
    linux = read_tigr(linux_path)
    assert windows == linux, "Windows and WSL plans differ"
    plan, members, edges, starters = windows
    expected = {unit["id"]: unit for unit in upstream["units"]}
    assert set(plan) == set(expected) == set(members) == set(edges)
    for name, unit in expected.items():
        assert members[name] == sorted(unit["files"]), name
        assert edges[name] == sorted(unit["internal_deps"]), name
        assert plan[name][0] == unit["wave"], name
    assert starters == upstream["start_here"] == ["core.py"]
    assert plan["hazard.py"][1] == expected["hazard.py"]["status"] == "blocked"
    print(f"PASS {len(plan)} groups, {sum(map(len, edges.values()))} edges and dependency waves agree")
    print("PASS both recommend core.py first and block dynamic code in hazard.py")
    for name, unit in expected.items():
        if plan[name][1] != unit["status"]:
            print(f"classification difference: {name} Tigr={plan[name][1]} upstream={unit['status']}")


if __name__ == "__main__":
    main()
