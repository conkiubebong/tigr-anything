"""Compare a mixed C/C++ port plan with the same GCC's preprocessing output."""

import json
from pathlib import Path
import re
import subprocess
import sys


SOURCES = {
    "src/main.c": '#include "public api.h"\n#include "detail # money$.h"\n#include <stdio.h>\n'
                  '#if ENABLE_EXTRA\n#include "extra.h"\n#endif\n'
                  'int main(void) { return api(); }\n',
    "src/api.c": '#include "public api.h"\n#include "base.h"\nint api(void) { return base(); }\n',
    "src/base.c": '#include "base.h"\nint base(void) { return 3; }\n',
    "src/extra.c": '#include "extra.h"\nint extra(void) { return 2; }\n',
    "src/cycle_a.c": '#include "a.h"\n#include "b.h"\nint a(void) { return 1; }\n',
    "src/cycle_b.c": '#include "b.h"\n#include "a.h"\nint b(void) { return 0; }\n',
    "src/standalone.cpp": '#include "cpp.hpp"\n#ifndef __cplusplus\n#error expected C++\n#endif\n'
                          'int value() { return 8; }\n',
    "src/outside.c": '#include "../../outside header.h"\nint outside(void) { return OUTSIDE; }\n',
    "src/bad.c": '#include "missing-fixture.h"\n',
    "include/public api.h": "int api(void);\n",
    "include/base.h": "int base(void);\n",
    "include/extra.h": "int extra(void);\n",
    "include/a.h": "int a(void);\n",
    "include/b.h": "int b(void);\n",
    "include/cpp.hpp": "int value();\n",
    "include/detail # money$.h": "#define PRIVATE 12\n",
}


def native_paths(text, source):
    # Convert GNU depfile continuations and quoted filenames independently.
    collapsed = re.sub(r"\\\r?\n[ \t]*", " ", text.removeprefix("oracle:"))
    entries = re.findall(r"(?:\\[ \t#:]|\$\$|[^ \t\r\n])+", collapsed)
    paths = [Path(re.sub(r"\\([ \t#:])", r"\1", item).replace("$$", "$")).resolve() for item in entries]
    assert paths.pop(0) == source
    return set(paths)


def main():
    cli, gcc, scratch = [Path(arg).resolve() for arg in sys.argv[1:4]]
    scratch.mkdir()
    root = scratch / "C and C++ project"
    for relative, contents in SOURCES.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
    (scratch / "outside header.h").write_text("#define OUTSIDE 17\n", encoding="utf-8")
    inventory = scratch / "inventory.json"
    units = [
        {"path": "src/main.c", "defines": ["ENABLE_EXTRA=1"], "standard": "c11"},
        {"path": "src/api.c", "headers": ["include/public api.h"]},
        {"path": "src/base.c", "headers": ["include/base.h"]},
        {"path": "src/extra.c", "headers": ["include/extra.h"]},
        {"path": "src/cycle_a.c", "headers": ["include/a.h"]},
        {"path": "src/cycle_b.c", "headers": ["include/b.h"]},
        {"path": "src/standalone.cpp", "headers": ["include/cpp.hpp"], "standard": "c++17"},
        {"path": "src/outside.c"},
    ]

    def write_manifest(*selected):
        inventory.write_text(json.dumps({"includeDirs": ["include"], "units": selected}), encoding="utf-8")

    def run(expected, *args):
        result = subprocess.run([cli, "analyze-c", *args], text=True, encoding="utf-8",
                                capture_output=True, cwd=scratch, timeout=30)
        assert result.returncode == expected, result
        return result.stdout

    write_manifest(*units)
    report = json.loads(run(0, gcc, root, inventory, "5000"))
    assert report["schema"] == "tigr-anything/c-workspace@1"
    actual = {row["path"]: row for row in report["units"]}
    assert len(actual) == len(units)
    for unit in units:
        row = actual[unit["path"]]
        command = [gcc, "-MM", "-MF", "-", "-MQ", "oracle", "-x", row["language"]]
        if row["standard"]:
            command += ["-std=" + row["standard"]]
        command += ["-I", root / "include", *("-D" + define for define in row["defines"]), root / unit["path"]]
        original = subprocess.check_output(command, cwd=scratch, text=True, encoding="utf-8")
        assert {root / rel for rel in row["includes"]} | {Path(path) for path in row["externalIncludes"]} == \
            native_paths(original, root / unit["path"])
    groups = {row["id"]: row for row in report["groups"]}
    assert groups["src/main.c"]["wave"] == 2
    assert groups["src/api.c"]["wave"] == 1
    assert actual["src/main.c"]["dependsOn"] == ["src/api.c", "src/extra.c"]
    assert actual["src/main.c"]["unownedIncludes"] == ["include/detail # money$.h"]
    assert actual["src/cycle_a.c"]["group"] == actual["src/cycle_b.c"]["group"] == "src/cycle_a.c"
    assert groups["src/cycle_a.c"]["files"] == ["include/a.h", "include/b.h", "src/cycle_a.c", "src/cycle_b.c"]
    assert report["startHere"] == ["src/cycle_a.c", "src/base.c", "src/extra.c", "src/standalone.cpp"]
    assert groups["src/outside.c"]["risks"] == ["outside-project-include"]
    assert actual["src/standalone.cpp"]["language"] == "c++"
    (scratch / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("PASS GCC user include parity, Make quoting, C++ mode, cyclic units and dependency-first ranking")

    write_manifest(dict(units[0], defines=["ENABLE_EXTRA=0"]), *units[1:])
    inactive = json.loads(run(0, gcc, root, inventory, "5000"))
    assert inactive["units"][0]["dependsOn"] == ["src/api.c"]
    assert "include/extra.h" not in inactive["units"][0]["includes"]
    assert not any(path.suffix in (".o", ".obj", ".d", ".gcm") for path in scratch.rglob("*"))
    write_manifest(units[1], dict(units[2], headers=units[1]["headers"]))
    assert "duplicate owner" in run(2, gcc, root, inventory, "5000")
    write_manifest(dict(units[0], defines=["-include=bogus"]))
    assert "invalid C macro name" in run(2, gcc, root, inventory, "5000")
    write_manifest(dict(units[0], path="../outside.c"))
    assert "project-relative" in run(2, gcc, root, inventory, "5000")
    write_manifest({"path": "src/bad.c"})
    assert "missing-fixture.h" in run(2, gcc, root, inventory, "5000")
    assert "launch" in run(2, scratch / "missing-gcc", root, inventory, "5000")
    print("PASS macro-controlled includes, missing header, launch failure and manifest validation")


if __name__ == "__main__":
    main()
