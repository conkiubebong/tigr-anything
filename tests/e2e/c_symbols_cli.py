"""Validate object symbol edges against GNU nm and a real relocatable link."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def scan(nm, obj, mode):
    listing = subprocess.check_output(
        [nm, "-g", "-P", "--no-demangle", mode, obj],
        encoding="utf-8",
    )
    return {tuple(line.split()[:2]) for line in listing.splitlines() if line.strip()}


def main():
    cli, gcc, nm, scratch = [Path(arg).resolve() for arg in sys.argv[1:5]]
    scratch.mkdir()
    project = scratch / "symbol project"
    for directory in ["src", "obj", "include"]:
        (project / directory).mkdir(parents=True)
    cases = {
        "helper.c": 'int helper(void) { return 7; }\n',
        "consumer.c": '#include "consumer.h"\nextern int helper(void);\nextern int outside_runtime(void);\n'
                      'int entry(void) { return helper() + outside_runtime(); }\n',
        "first.c": 'int duplicate(void) { return 1; }\n',
        "second.c": 'int duplicate(void) { return 2; }\n',
        "ambiguous.c": 'extern int duplicate(void);\nint invoke_duplicate(void) { return duplicate(); }\n',
        "downstream.c": 'extern int invoke_duplicate(void);\nint downstream(void) { return invoke_duplicate(); }\n',
        "provider.cpp": 'int transform(int x) { return x * 4; }\n',
        "client.cpp": 'int transform(int x);\nint client() { return transform(3); }\n',
        "tentative.c": 'int common_item;\n',
        "common_consumer.c": 'extern int common_item;\nint get_common(void) { return common_item; }\n',
        "weak_consumer.c": 'extern int optional_hook(void) __attribute__((weak));\n'
                           'int check_weak(void) { return optional_hook ? optional_hook() : 0; }\n',
    }
    (project / "include/consumer.h").write_text("int entry(void);\n", encoding="utf-8")
    inventory = scratch / "inventory.json"
    units = []
    objects = {}
    for name, source in cases.items():
        path = project / "src" / name
        path.write_text(source, encoding="utf-8")
        obj = project / "obj" / (path.stem + ".o")
        subprocess.run([gcc, "-O0", "-fcommon", "-I", project / "include", "-c", path, "-o", obj],
                       cwd=scratch, check=True, capture_output=True)
        row = {"path": f"src/{name}", "object": obj.relative_to(project).as_posix()}
        if name == "consumer.c":
            row["headers"] = ["include/consumer.h"]
        units.append(row)
        objects[row["path"]] = obj
    hashes = {path: sha256(obj.read_bytes()).hexdigest() for path, obj in objects.items()}

    def manifest(rows):
        inventory.write_text(json.dumps({"includeDirs": ["include"], "units": rows}), encoding="utf-8")

    def run(expected, *options):
        result = subprocess.run([cli, "analyze-c", gcc, project, inventory, "5000", *options],
                                cwd=scratch, text=True, encoding="utf-8", capture_output=True, timeout=45)
        assert result.returncode == expected, result
        return result.stdout

    manifest(units)
    assert "requires --nm" in run(2)
    report = json.loads(run(0, "--nm", nm))
    assert report["symbolAnalysis"]
    rows = {unit["path"]: unit for unit in report["units"]}
    groups = {group["id"]: group for group in report["groups"]}
    definitions = {}
    for path, obj in objects.items():
        row = rows[path]
        definitions[path] = scan(nm, obj, "--defined-only")
        references = scan(nm, obj, "--undefined-only")
        assert {(item["name"], item["kind"]) for item in row["definitions"]} == definitions[path]
        assert {(item["name"], item["kind"]) for item in row["symbolReferences"]} == references
    core = rows["src/consumer.c"]
    assert core["dependsOn"] == ["src/helper.c"]
    assert any(link["name"] == "helper" and link["provider"] == "src/helper.c" for link in core["symbolReferences"])
    assert any(link["name"] == "outside_runtime" and link["state"] == "external" for link in core["symbolReferences"])
    assert groups["src/consumer.c"]["wave"] == 1
    assert groups["src/ambiguous.c"]["status"] == "blocked"
    assert any(link["state"] == "ambiguous" and set(link["candidates"]) == {"src/first.c", "src/second.c"}
               for link in rows["src/ambiguous.c"]["symbolReferences"])
    assert groups["src/downstream.c"]["blockedDependency"]
    cpp = rows["src/client.cpp"]
    targets = {symbol for symbol, _ in definitions["src/provider.cpp"]}
    assert any(link["name"] in targets and link["provider"] == "src/provider.cpp" for link in cpp["symbolReferences"])
    assert groups["src/client.cpp"]["wave"] == 1
    common = next(link for link in rows["src/common_consumer.c"]["symbolReferences"] if link["name"] == "common_item")
    assert common["state"] == "non-strong-provider" and common["candidates"] == ["src/tentative.c"]
    assert groups["src/common_consumer.c"]["wave"] == 0
    assert report["startHere"] == ["src/helper.c", "src/provider.cpp"]
    weak = rows["src/weak_consumer.c"]
    refs = [link for link in weak["symbolReferences"] if link["name"] == "optional_hook"]
    assert refs and all(link["state"] == "weak-reference" and not link["provider"] for link in refs)
    assert weak["dependsOn"] == []
    assert hashes == {path: sha256(obj.read_bytes()).hexdigest() for path, obj in objects.items()}
    (scratch / "symbols.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    combined = scratch / "combined.o"
    subprocess.run([gcc, "-nostdlib", "-r", "-o", combined, objects["src/consumer.c"], objects["src/helper.c"]],
                   cwd=scratch, check=True, capture_output=True)
    undefined = {symbol for symbol, _ in scan(nm, combined, "--undefined-only")}
    assert "helper" not in undefined and "outside_runtime" in undefined
    print("PASS exact GNU nm inventory, real link-supplied C symbol, mangled C++ symbols, ranked starters, weak, common and ambiguous references")

    manifest([dict(units[0], object="obj/absent.o")])
    assert "missing C object" in run(2, "--nm", nm)
    manifest([units[0], dict(units[1], object=units[0]["object"])])
    assert "duplicate or missing C object" in run(2, "--nm", nm)
    manifest(units)
    assert "nm definitions" in run(2, "--nm", scratch / "missing-nm")
    (project / "obj/bad.o").write_bytes(b"not an object\n")
    manifest([dict(units[0], object="obj/bad.o")])
    assert "nm definitions" in run(2, "--nm", nm)
    print("PASS object preflight, launch failure, invalid object and byte preservation")


if __name__ == "__main__":
    main()
