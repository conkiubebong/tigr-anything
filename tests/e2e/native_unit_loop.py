"""End-to-end check of the Go and Rust one-function porting loop.

usage: native_unit_loop.py DAOMAI TIGR_JSON_DIR EMPTY_SCRATCH [go] [rust]

Needs the go and/or cargo command (or GO / CARGO). Windows x64.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TOOL = HERE.parents[1] / "adapters" / "python" / "tigr_unit.py"

TALLY = '''def NAME(words: list[str], totals: dict[str, int]) -> int:
    added: int = 0
    for word in words:
        if word == "":
            raise ValueError("empty word: \\"\\"")
        if word not in totals:
            added += 1
            totals[word] = 0
        totals[word] += 1
    return added
'''
# Wrong on purpose: it checks every word first, so it leaves `totals` untouched on an error.
EAGER = TALLY.replace("    added: int = 0\n", '    if "" in words:\n        raise ValueError("empty word: \\"\\"")\n    added: int = 0\n')
SCALE = '''def NAME(values: list[float], factor: float) -> float:
    total: float = 0.0
    for index in range(len(values)):
        values[index] = values[index] * factor
        total += values[index]
    return total
'''
CHECKSUM = '''def NAME(data: list[int], seed: int, weight: float) -> int:
    result: int = seed
    for value in data:
        result = (result * 31 + value) & 4294967295
    if weight / 2.0 > 100.0:
        return (result + 1) & 4294967295
    return result
'''
LANGUAGES = {
    "go": {"fixture": "go_unit", "source": "stats.go", "names": ("Tally", "Scale", "Checksum"),
           "app": [os.environ.get("GO", "go"), "run", "./app"]},
    "rust": {"fixture": "rust_unit", "source": "src/lib.rs", "names": ("tally", "scale", "checksum"),
             "app": [os.environ.get("CARGO", "cargo"), "run", "--quiet", "--release"]},
}


def check(condition, message):
    if not condition:
        raise SystemExit("FAIL: " + message)


def tool(*arguments, expect=0):
    result = subprocess.run([sys.executable, "-B", str(TOOL), *map(str, arguments)],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    check(result.returncode == expect, f"{arguments[0]} exited {result.returncode}\n{result.stdout}{result.stderr}")
    return result.stdout


def application(command, project, disabled=False):
    env = dict(os.environ)
    env.pop("TIGR_ANYTHING_DISABLE", None)
    if disabled:
        env["TIGR_ANYTHING_DISABLE"] = "1"
    result = subprocess.run(command, cwd=project, env=env, capture_output=True)
    check(result.returncode == 0, f"application failed:\n{result.stderr.decode('utf-8', 'replace')[-3000:]}")
    return result.stdout, result.stderr.decode("utf-8", "replace")


def run(language, daomai, json_dir, scratch):
    setup = LANGUAGES[language]
    project = scratch / language
    shutil.copytree(HERE.parent / "fixtures" / setup["fixture"], project)
    source = project / setup["source"]
    pristine = source.read_bytes()
    before, _ = application(setup["app"], project)
    units = []
    for name, port in zip(setup["names"], (TALLY, SCALE, CHECKSUM)):
        tool("bridge", source, name, "--json-module", json_dir)
        unit = next(path for path in (source.parent if language == "go" else project).joinpath("tigr").iterdir()
                    if path.name.endswith("_" + name.lower()))
        units.append(unit)
        inputs = unit / "inputs.jsonl"
        sample = {TALLY: ['[["x", "", "y"], {"x": 1}]', '[["z", "z"], {}]'], SCALE: ['[[1.5, -0.0], 2.0]'],
                  CHECKSUM: ['[[255, 255, 0], 4294967295, 200.5]', '[[], 0, 201.0]']}[port]
        inputs.write_text("\n".join(sample) + "\n", encoding="utf-8")
        tool("record", unit, "--inputs", inputs)
        tool("gate", unit, "--daomai", daomai, expect=1)  # the stub
        tool("enable", unit, expect=1)
        if port is TALLY:
            (unit / "port.tg").write_text(EAGER.replace("NAME", name), encoding="utf-8")
            report = tool("diff", unit, "--daomai", daomai, expect=1)
            check("arguments after the call" in report, "partial mutation was not caught:\n" + report)
        (unit / "port.tg").write_text(port.replace("NAME", name), encoding="utf-8")
        tool("diff", unit, "--daomai", daomai)
        tool("gate", unit, "--daomai", daomai)
        tool("enable", unit)
        print(f"{language}: ported {name}")

    for unit in units:
        shutil.rmtree(Path(os.environ["TEMP"]) / "tigr-anything" / digest(unit), ignore_errors=True)
    ported, errors = application(setup["app"], project)
    check(ported == before, f"the ports behave differently:\n{before.decode()}\n---\n{ported.decode()}")
    check("tigr-anything" not in errors, errors)
    for unit in units:
        check((Path(os.environ["TEMP"]) / "tigr-anything" / digest(unit)).is_dir(), f"{unit.name} was not loaded")
    check(application(setup["app"], project, disabled=True)[0] == before, "disabled run differs")
    # Recording again must call the originals, not the enabled wrappers.
    tool("record", units[0], "--inputs", units[0] / "inputs.jsonl")
    for unit in units:
        tool("disable", unit)
    check(source.read_bytes() == pristine, "disable did not restore the source")
    check(application(setup["app"], project)[0] == before, "restored program differs")
    print(f"{language}: PASS")
    print(before.decode("utf-8", "replace").strip().splitlines()[-1])


def digest(unit):
    import hashlib
    return hashlib.sha256((unit / "enabled.dll").read_bytes()).hexdigest()[:16] if (unit / "enabled.dll").is_file() else "none"


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    daomai, json_dir, scratch = (Path(arg).resolve() for arg in sys.argv[1:4])
    check(scratch.is_dir() and not any(scratch.iterdir()), "scratch must be an empty folder")
    for language in sys.argv[4:] or list(LANGUAGES):
        run(language, daomai, json_dir, scratch)


if __name__ == "__main__":
    main()
