"""End to end: bridge, record, diff, gate, enable and disable on the owned fixture.

usage: python python_unit_loop.py DAOMAI TIGR_JSON_DIR EMPTY_SCRATCH_DIR
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "adapters" / "python" / "tigr_unit.py"

PORTS = {
    "word_counts": '''
def word_counts(text: str, minimum: int) -> dict[str, int]:
    if minimum < 1:
        raise ValueError("minimum must be positive")
    counts: dict[str, int] = {}
    for word in text.split(" "):
        if word != "":
            counts[word] = counts.get(word, 0) + 1
    kept: dict[str, int] = {}
    for word in counts:
        if counts[word] >= minimum:
            kept[word] = counts[word]
    return kept
''',
    "normalize": '''
def normalize(values: list[float], scale: float) -> float:
    total: float = 0.0
    for index in range(len(values)):
        values[index] = values[index] * scale
        total += values[index]
    print("scaled", len(values))
    return total / float(len(values))
''',
    "group": '''
def group(rows: list[list[str]]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for row in rows:
        if len(row) < 2:
            raise IndexError("short row")
        if row[0] not in result:
            empty: list[str] = []
            result[row[0]] = empty
        result[row[0]].append(row[1])
    return result
''',
}


def main(daomai, json_dir, scratch):
    scratch = Path(scratch).resolve()
    module = scratch / "textkit.py"
    shutil.copyfile(ROOT / "tests" / "fixtures" / "python_unit" / "textkit.py", module)
    original = module.read_bytes()
    env = dict(os.environ, DAOMAI=daomai, TIGR_JSON=json_dir, PYTHONDONTWRITEBYTECODE="1")

    def run(expected, *args):
        result = subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True,
                                text=True, encoding="utf-8", env=env, cwd=scratch)
        output = result.stdout + result.stderr
        assert result.returncode == expected, f"{args} -> {result.returncode}\n{output}"
        return output

    for name, port in PORTS.items():
        unit = scratch / "tigr" / f"textkit_{name}"
        run(0, "bridge", module, name)
        # Inputs that random generation rarely reaches.
        extra = {"word_counts": '["a b a  b a", 2]\n', "normalize": "[[1.5, -2.0], 3.0]\n",
                 "group": '[[["k", "1"], ["k", "2"], ["j", "3"]]]\n'}[name]
        (scratch / "inputs.jsonl").write_text(extra, encoding="utf-8")
        run(0, "record", unit, "--inputs", scratch / "inputs.jsonl")
        assert "refused" in run(1, "enable", unit)
        assert "port is not a stub" in run(1, "gate", unit)
        (unit / "port.tg").write_text(port, encoding="utf-8")
        run(0, "diff", unit)
        assert "gate passed" in run(0, "gate", unit)
        print("ported", name)

    unit = scratch / "tigr" / "textkit_group"
    # A changed port invalidates the earlier gate.
    (unit / "port.tg").write_text(PORTS["group"].replace('"short row"', '"short"'), encoding="utf-8")
    assert "refused" in run(1, "enable", unit)
    assert "message" in run(1, "diff", unit)
    # A runtime fault is a failed case, not a crashed tool. DaoMai 0.2.4 and later raise it as
    # an exception; earlier compilers end the worker process.
    unguarded = PORTS["group"].replace('        if len(row) < 2:\n            raise IndexError("short row")\n', "")
    (unit / "port.tg").write_text(unguarded, encoding="utf-8")
    output = run(1, "diff", unit)
    assert "list index out of range" in output or "ended the process" in output, output
    (unit / "port.tg").write_text(PORTS["group"], encoding="utf-8")
    run(0, "gate", unit)

    for name in PORTS:
        unit = scratch / "tigr" / f"textkit_{name}"
        run(0, "gate", unit)
        run(0, "enable", unit)
    check = '''
import sys
sys.path.insert(0, ".")
import textkit
for name in ("word_counts", "normalize", "group"):
    assert hasattr(getattr(textkit, name), "__wrapped__"), name
assert textkit.word_counts("x y x") == {"x": 2, "y": 1}
assert textkit.word_counts(text="x y x", minimum=2) == {"x": 2}
values = [1.0, 2.0]
alias = values
assert textkit.normalize(values, 2.0) == 3.0 and alias == [2.0, 4.0]
# Outside the declared types: the original answers.
assert textkit.normalize([1, 2], 2) == 3.0
try:
    textkit.group([["only"]])
except IndexError as error:
    assert str(error) == "short row"
else:
    raise AssertionError("no error")
print("enabled ok")
'''
    result = subprocess.run([sys.executable, "-c", check], cwd=scratch, capture_output=True, text=True,
                            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert result.returncode == 0 and "enabled ok" in result.stdout, result.stdout + result.stderr

    for name in PORTS:
        run(0, "disable", scratch / "tigr" / f"textkit_{name}")
    assert module.read_bytes() == original, "disable did not restore the original bytes"
    print("PASS")


if __name__ == "__main__":
    main(*sys.argv[1:4])
