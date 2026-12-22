"""Compare workspace reports with Cargo's metadata resolver on owned projects."""

import json
import os
from pathlib import Path
import subprocess
import sys


def write_package(root, name, source, manifest_extra="", source_path="src/lib.rs"):
    root.mkdir(parents=True)
    (root / "Cargo.toml").write_text(
        f'[package]\nname = "{name}"\nversion = "0.1.0"\nedition = "2021"\n' + manifest_extra,
        encoding="utf-8",
    )
    path = root / source_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")


def main():
    cli, cargo, scratch = [Path(value).resolve() for value in sys.argv[1:4]]
    scratch.mkdir()
    root = scratch / "dự án Rust"
    root.mkdir()
    manifest = root / "Cargo.toml"
    manifest.write_text(
        '[workspace]\nresolver = "2"\nmembers = ["crates/*"]\ndefault-members = ["crates/runner"]\n'
        '[workspace.dependencies]\nlogic = { path = "crates/logic", package = "logic-core" }\n',
        encoding="utf-8",
    )
    members = root / "crates"
    write_package(members / "logic", "logic-core", "mod arithmetic;\npub fn first() -> i32 { 7 }\n")
    (members / "logic/src/arithmetic.rs").write_text("pub fn second() -> i32 { 9 }\n", encoding="utf-8")
    write_package(members / "helper", "helper", "pub fn helper() -> i32 { 5 }\n", "[features]\nfast = []\n")
    write_package(members / "native", "native", "pub unsafe fn native() -> i32 { 1 }\n",
                  'links = "native_fixture"\n')
    (members / "native/build.rs").write_text('fn main() { panic!("fixture must not build"); }\n', encoding="utf-8")
    write_package(
        members / "glue", "glue", "pub fn glue() -> i32 { 1 }\n",
        '[dependencies]\nnative = { path = "../native" }\n',
    )
    for name in ("extras", "build-helpers", "test-helpers", "platform-bridge"):
        write_package(members / name, name, "pub fn empty() {}\n")
    write_package(
        members / "runner", "runner", "mod command;\nfn main() { command::entry(); }\n",
        '[[bin]]\nname = "runner"\npath = "entry/main.rs"\n'
        '[[bin]]\nname = "extra-tool"\npath = "entry/extra.rs"\nrequired-features = ["tools", "helper/fast"]\n'
        '[features]\ndefault = ["base"]\nbase = []\ntools = ["dep:extras", "helper/fast"]\n'
        '[dependencies]\nlogic.workspace = true\nhelper = { path = "../helper" }\n'
        'glue = { path = "../glue" }\nextras = { path = "../extras", optional = true }\n'
        '[build-dependencies]\nbuild-helpers = { path = "../build-helpers" }\n'
        '[dev-dependencies]\ntest-helpers = { path = "../test-helpers" }\n'
        "[target.'cfg(windows)'.dependencies]\nplatform-bridge = { path = '../platform-bridge' }\n",
        "entry/main.rs",
    )
    (members / "runner/entry/command.rs").write_text("pub fn entry() {}\n", encoding="utf-8")
    (members / "runner/entry/extra.rs").write_text("fn main() {}\n", encoding="utf-8")
    (members / "runner/build.rs").write_text('fn main() { panic!("fixture must not build"); }\n', encoding="utf-8")

    env = dict(os.environ, CARGO_TARGET_DIR=str(scratch / "cargo-target"))
    cmd = [cargo, "metadata", "--format-version", "1", "--offline", "--manifest-path", manifest]

    def run(code, *args):
        proc = subprocess.run([cli, *args], text=True, encoding="utf-8", capture_output=True, cwd=scratch, env=env, timeout=45)
        assert proc.returncode == code, proc
        return proc.stdout

    report = json.loads(run(0, "analyze-rust-workspace", cargo, manifest, "30000"))
    (scratch / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    assert report["schema"] == "tigr-anything/cargo-workspace@1"
    assert Path(report["workspaceRoot"]) == root
    packages = {row["name"]: row for row in report["packages"]}
    groups = {row["id"]: row for row in report["groups"]}

    assert not (root / "Cargo.lock").exists()
    raw = json.loads(subprocess.check_output(cmd + ["--no-deps"], encoding="utf-8", cwd=scratch, env=env))
    full = json.loads(subprocess.check_output(cmd, encoding="utf-8", cwd=scratch, env=env))
    (scratch / "cargo-resolved.json").write_text(json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8")
    cargo_packages = {row["id"]: row for row in raw["packages"]}
    assert set(packages) == {pkg["name"] for pkg in cargo_packages.values()}
    assert {pkg["name"] for pkg in packages.values() if pkg["defaultMember"]} == {"runner"}
    assert {pkg["name"] for pkg in packages.values() if pkg["reachable"]} == {
        "runner", "logic-core", "helper", "native", "glue",
    }
    runner = packages["runner"]
    target = next(row for row in runner["targets"] if row["name"] == "runner")
    assert target["source"] == "crates/runner/entry/main.rs"
    assert target["files"] == ["crates/runner/entry/command.rs", "crates/runner/entry/main.rs"]
    assert next(row for row in runner["targets"] if row["name"] == "extra-tool")["requiredFeatures"] == ["tools", "helper/fast"]
    assert {"build-script", "feature-gated-target"} <= set(runner["risks"])
    declarations = {row["name"]: row for row in runner["dependencies"]}
    assert declarations["logic-core"]["alias"] == "logic"
    assert declarations["logic-core"]["member"] == "crates/logic/Cargo.toml"
    assert declarations["extras"]["optional"] and not declarations["extras"]["requiredRuntime"]
    assert declarations["platform-bridge"]["target"] == "cfg(windows)"
    assert declarations["build-helpers"]["kind"] == "build"
    assert declarations["test-helpers"]["kind"] == "dev"

    for node in full["resolve"]["nodes"]:
        if node["id"] not in cargo_packages:
            continue
        package = packages[cargo_packages[node["id"]]["name"]]
        required = {
            packages[cargo_packages[dep["pkg"]]["name"]]["manifest"] for dep in node["deps"]
            if dep["pkg"] in cargo_packages
            and any(kind["kind"] is None and kind["target"] is None for kind in dep["dep_kinds"])
        }
        assert set(groups[package["group"]]["dependsOn"]) == required
    assert groups[runner["group"]]["wave"] == 2
    assert groups[packages["glue"]["group"]]["wave"] == 1
    assert packages["native"]["nativeLinks"] == "native_fixture"
    assert "native-link-declaration" in packages["native"]["risks"]
    assert groups[packages["native"]["group"]]["status"] == "blocked"
    assert groups[runner["group"]]["blockedDependency"] and groups[packages["glue"]["group"]]["blockedDependency"]
    assert report["startHere"] == ["crates/logic/Cargo.toml", "crates/helper/Cargo.toml"]
    assert not (scratch / "cargo-target" / "debug").exists()
    print("PASS Cargo member glob, default reachability, inherited alias, conditional edges, custom targets, waves and ranked starters")

    assert report["dependencyGraph"] == "declared"
    lock = root / "Cargo.lock"
    original_lock = lock.read_bytes()
    windows_target = "x86_64-pc-windows-gnu"
    linux_target = "x86_64-unknown-linux-gnu"
    for triple, flags, cargo_flags, extra, base in [
        (windows_target, [], [], False, True),
        (linux_target, ["--features", "runner/tools", "--no-default-features"],
         ["--features", "runner/tools", "--no-default-features"], True, False),
        (windows_target, ["--all-features"], ["--all-features"], True, True),
        (linux_target, [], [], False, True),
    ]:
        selected = json.loads(run(0, "analyze-rust-workspace", cargo, manifest, "30000",
                                  "--target", triple, *flags))
        oracle = json.loads(subprocess.check_output(
            cmd + ["--locked", "--filter-platform", triple, *cargo_flags],
            encoding="utf-8", cwd=scratch, env=env,
        ))
        assert selected["dependencyGraph"] == "resolved" and selected["platform"] == triple
        assert selected["defaultFeatures"] == ("--no-default-features" not in flags)
        assert selected["allFeatures"] == ("--all-features" in flags)
        selected_packages = {pkg["id"]: pkg for pkg in selected["packages"]}
        selected_groups = {group["id"]: group for group in selected["groups"]}
        for node in oracle["resolve"]["nodes"]:
            if node["id"] not in selected_packages:
                continue
            package = selected_packages[node["id"]]
            assert package["enabledFeatures"] == sorted(node["features"])
            expected_edges = {
                (dep["pkg"], dep["name"], kind["kind"] or "normal", kind["target"] or "")
                for dep in node["deps"] for kind in dep["dep_kinds"]
            }
            observed_edges = {
                (dep["id"], dep["alias"], dep["kind"], dep["target"])
                for dep in package["resolvedDependencies"]
            }
            assert observed_edges == expected_edges
            expected_normal_members = {
                selected_packages[edge[0]]["manifest"]
                for edge in expected_edges if edge[2] == "normal" and edge[0] in selected_packages
            }
            assert set(selected_groups[package["group"]]["dependsOn"]) == expected_normal_members
        by_name = {pkg["name"]: pkg for pkg in selected["packages"]}
        resolved_runner = by_name["runner"]
        assert ("tools" in resolved_runner["enabledFeatures"]) == extra
        assert ("base" in resolved_runner["enabledFeatures"]) == base
        assert ("fast" in by_name["helper"]["enabledFeatures"]) == extra
        extra_target = next(target for target in resolved_runner["targets"] if target["name"] == "extra-tool")
        assert extra_target["featureEligible"] == extra
        assert bool(extra_target["files"]) == extra
        assert by_name["extras"]["reachable"] == extra
        assert by_name["platform-bridge"]["reachable"] == (triple == windows_target)
        assert not by_name["test-helpers"]["reachable"]
        assert not by_name["build-helpers"]["reachable"]
        assert selected_groups[resolved_runner["group"]]["wave"] == 2
        assert by_name["native"]["group"] not in selected["startHere"]
        assert lock.read_bytes() == original_lock
        tag = "all" if "--all-features" in flags else ("tools" if extra else "default")
        (scratch / f"{triple}-{tag}-report.json").write_text(
            json.dumps(selected, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    assert not (scratch / "cargo-target" / "debug").exists()
    assert "requires --target" in run(2, "analyze-rust-workspace", cargo, manifest, "30000", "--features", "tools")
    assert "without other Cargo feature flags" in run(2, "analyze-rust-workspace", cargo, manifest, "30000",
                                                      "--target", linux_target, "--features", "tools", "--all-features")
    assert lock.read_bytes() == original_lock
    print("PASS locked Windows and Linux target graphs, selected features, active target files and unchanged Cargo.lock")

    outside = scratch / "outside-path"
    write_package(outside, "outside-path", "pub fn identity() {}\n")
    single = scratch / "singleton"
    write_package(single, "singleton", "pub fn entry() {}\n",
                  '[dependencies]\noutside-path = { path = "../outside-path" }\n')
    external = json.loads(run(0, "analyze-rust-workspace", cargo, single / "Cargo.toml", "30000"))
    assert external["packages"][0]["dependencies"][0]["member"] == ""
    assert external["groups"][0]["risks"] == ["outside-workspace-path-dependency"]
    assert not external["startHere"]
    assert "cargo metadata exited" in run(2, "analyze-rust-workspace", cargo, single / "Cargo.toml",
                                          "30000", "--target", linux_target)
    assert not (single / "Cargo.lock").exists()
    subprocess.check_output([cargo, "metadata", "--offline", "--format-version", "1",
                             "--manifest-path", single / "Cargo.toml"], cwd=scratch, env=env)
    locked = json.loads(run(0, "analyze-rust-workspace", cargo, single / "Cargo.toml", "30000",
                            "--target", linux_target))
    assert locked["packages"][0]["resolvedDependencies"][0]["member"] == ""
    assert locked["groups"][0]["risks"] == ["outside-workspace-path-dependency"]
    assert not locked["startHere"]
    assert "cargo metadata launch" in run(2, "analyze-rust-workspace", scratch / "missing-cargo", manifest, "1000")
    invalid = scratch / "invalid.toml"
    invalid.write_text("[invalid", encoding="utf-8")
    assert "cargo metadata exited" in run(2, "analyze-rust-workspace", cargo, invalid, "30000")
    print("PASS outside-workspace paths and Cargo launch or manifest failures")


if __name__ == "__main__":
    main()
