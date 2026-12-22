"""Compare Go CLI and MCP dependency plans with the Go toolchain's inventory."""

import json
from pathlib import Path
import shutil
import subprocess


def _go_list(path):
    data = path.read_text(encoding="utf-8-sig")
    parser = json.JSONDecoder()
    packages = []
    while (data := data.lstrip()):
        package, length = parser.raw_decode(data)
        packages.append(package)
        data = data[length:]
    return packages


def verify_go_tools(cli, fixture, scratch, oracle, result, env):
    selected = _go_list(oracle)
    module = selected[0]["Module"]["Path"]
    expected = {package["ImportPath"]: package for package in selected}
    root = scratch / "Go project 🐯"
    shutil.copytree(fixture, root)
    files = []
    for package in selected:
        relative = package["ImportPath"].removeprefix(module).lstrip("/")
        for filename in package.get("GoFiles", []) + package.get("TestGoFiles", []) + package.get("XTestGoFiles", []):
            files.append((Path(relative) / filename).as_posix())

    args = {"root": str(root), "files": sorted(files, reverse=True)}
    plan = result(70, "analyze_go", args)["structuredContent"]
    assert plan["language"] == "go" and plan["module"] == module
    assert plan["entries"] == sorted(path for path, package in expected.items() if package["Name"] == "main")
    assert plan["startHere"][0] == f"{module}/internal/calc"
    actual = {package["path"]: package for package in plan["packages"]}
    assert actual.keys() == expected.keys()
    edges = {name: set(package.get("Imports", [])) & expected.keys() for name, package in expected.items()}
    waves = {}

    def wave(name):
        if name not in waves:
            waves[name] = max([wave(dep) + 1 for dep in edges[name]] or [0])
        return waves[name]

    groups = {group["id"]: group for group in plan["groups"]}
    for name, package in actual.items():
        assert package["name"] == expected[name]["Name"]
        assert sorted(package["imports"]) == sorted(expected[name].get("Imports", []))
        assert set(package["dependsOn"]) == edges[name]
        assert set(package["nonlocalImports"]) == set(package["imports"]) - edges[name]
        assert package["unresolvedImports"] == []
        assert groups[name]["wave"] == wave(name)
    assert actual[f"{module}/internal/calc"]["tests"] == ["internal/calc/calc_test.go"]
    assert {"Double", "Format"} <= set(actual[f"{module}/internal/calc"]["exports"])
    assert not actual[f"{module}/internal/spare"]["reachable"]
    assert groups[f"{module}/internal/ffi"]["status"] == "blocked"
    assert groups[f"{module}/cmd/check"]["blockedDependency"]
    assert "build-constraint" in groups[f"{module}/internal/platform"]["risks"]
    native = subprocess.check_output([cli, "analyze-go", str(root), *files], cwd=scratch, env=env)
    assert plan["report"] == "\n".join(native.decode().splitlines())

    goos = oracle.stem.rsplit("-", 1)[1]
    feature = root / "internal/calc/feature.go"
    feature.write_text("//go:build feature\n\npackage calc\n\nfunc Feature() bool { return true }\n", encoding="utf-8")
    candidates = sorted(path.relative_to(root).as_posix() for path in root.rglob("*.go"))
    target = {"goos": goos, "goarch": "amd64"}
    selected_plan = result(81, "analyze_go", {"root": str(root), "files": candidates, "target": target})["structuredContent"]
    assert selected_plan["target"] == {**target, "tags": []}
    assert selected_plan["packages"] == plan["packages"] and selected_plan["groups"] == plan["groups"]
    assert selected_plan["excludedFiles"] == sorted(set(candidates) - set(files))
    native = subprocess.check_output(
        [cli, "analyze-go", str(root), "--target", goos, "amd64", *candidates], cwd=scratch, env=env,
    )
    assert selected_plan["report"] == "\n".join(native.decode().splitlines())
    tagged = result(82, "analyze_go", {
        "root": str(root), "files": candidates, "target": {**target, "tags": ["feature"]},
    })["structuredContent"]
    assert tagged["target"]["tags"] == ["feature"]
    assert "internal/calc/feature.go" not in tagged["excludedFiles"]
    native = subprocess.check_output(
        [cli, "analyze-go", str(root), "--target", goos, "amd64", "--tag", "feature", *candidates], cwd=scratch, env=env,
    )
    assert tagged["report"] == "\n".join(native.decode().splitlines())
    for index, invalid_target in enumerate(({"goos": goos}, {"goos": goos, "goarch": "invalid"}, {**target, "tags": [3]}), 83):
        response = result(index, "analyze_go", {"root": str(root), "files": candidates, "target": invalid_target})
        assert response["isError"]
    proc = subprocess.run([cli, "analyze-go", str(root), "--tag", "feature", *candidates],
                          cwd=scratch, env=env, capture_output=True)
    assert proc.returncode == 2
    print("PASS Go target inventory filtering matches go list with optional tags and exclusions")

    # The lexical analyzer can report invalid or incomplete inventories too.
    for package, text in {
        "foreign": 'package foreign\nimport "C"\n',
        "left": f'package left\nimport _ "{module}/right"\n',
        "right": f'package right\nimport _ "{module}/left"\n',
        "missing": f'package missing\nimport _ "{module}/not-present"\n',
    }.items():
        dest = root / package / "part.go"
        dest.parent.mkdir()
        dest.write_text(text, encoding="utf-8")
    diagnostics = result(71, "analyze_go", {
        "root": str(root), "files": [f"{name}/part.go" for name in ("foreign", "left", "right", "missing")],
    })["structuredContent"]
    fault_groups = {group["id"]: group for group in diagnostics["groups"]}
    assert fault_groups[f"{module}/foreign"]["status"] == "blocked"
    assert fault_groups[f"{module}/left"]["files"] == ["left/part.go", "right/part.go"]
    assert "import-cycle" in fault_groups[f"{module}/left"]["risks"]
    assert "unresolved-module-import" in fault_groups[f"{module}/missing"]["risks"]

    for malformed in ('package sample\n/*', 'package sample\nimport (\n"fmt"', 'var outside = 1'):
        (root / "invalid.go").write_text(malformed, encoding="utf-8")
        assert result(73, "analyze_go", {"root": str(root), "files": ["invalid.go"]})["isError"]

    nested = root / "nested"
    nested.mkdir()
    (nested / "go.mod").write_text("module example.test/nested\n", encoding="utf-8")
    (nested / "code.go").write_text("package nested\n", encoding="utf-8")
    for index, invalid in enumerate(([], ["../main.go"], [files[0], files[0]], ["nested/code.go"], [True]), 75):
        assert result(index, "analyze_go", {"root": str(root), "files": invalid})["isError"]
    broken = subprocess.run([cli, "analyze-go", str(root), "../main.go"], cwd=scratch, env=env, capture_output=True)
    assert broken.returncode == 2
    print(f"PASS Go CLI and MCP match go list for {len(expected)} packages and {sum(map(len, edges.values()))} edges")
