"""Check and run a portable toolkit archive outside the build tree."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

from mcp_stdio import exercise
from native_library_cli import verify_library_commands


def unpack(archive_path, bundle):
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        members = archive.infolist()
        assert all(member.compress_type == zipfile.ZIP_STORED for member in members)
        assert len(members) == len(set(archive.namelist()))
        manifest = json.loads(archive.read("bundle.json"))
        target = "windows-x64" if os.name == "nt" else "linux-x64"
        assert manifest["target"] == target
        assert archive_path.name == f'tigr-anything-v{manifest["version"]}-{target}.zip'
        assert set(archive.namelist()) == {"bundle.json"} | manifest["files"].keys()
        assert {"README.md", "LICENSE-APACHE", "LICENSE-MIT"} <= manifest["files"].keys()
        assert set(manifest["modules"]) == {"tigr_json", "tigr_fs", "tigr_win32", "tigr_xxhash"}
        for module, pin in manifest["modules"].items():
            assert pin["version"].startswith("v") and len(pin["source_sha256"]) == 64
            prefix = "licenses/" + module.replace("_", "-") + "/LICENSE"
            assert any(name.startswith(prefix) for name in manifest["files"]), module
        for member in members:
            data = archive.read(member)
            if member.filename != "bundle.json":
                assert hashlib.sha256(data).hexdigest() == manifest["files"][member.filename]
            destination = bundle / member.filename
            assert destination.resolve().is_relative_to(bundle)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            if member.filename.startswith("bin/"):
                assert member.external_attr >> 16 & 0o111
                if os.name != "nt":
                    destination.chmod(0o755)
        print("archive SHA-256", hashlib.sha256(archive_path.read_bytes()).hexdigest())
        return manifest


def main(archive_path, fixture, capture, scratch, original_library=None, candidate_library=None, go_oracle=None):
    bundle = scratch / "bundle"
    project = scratch / "consumer"
    project.mkdir()
    target = unpack(archive_path, bundle)
    suffix = ".exe" if os.name == "nt" else ""
    env = os.environ.copy()
    env["PATH"] = ""

    def command(cli, code, *args):
        process = subprocess.run([cli, *args], cwd=project, env=env, capture_output=True, timeout=15)
        assert process.returncode == code, process
        return process.stdout.decode("utf-8")

    name = "tigr-anything" + suffix
    expected_version = "tigr-anything " + target["version"]
    assert command(bundle / "bin" / name, 0, "--version").strip() == expected_version

    relocated = scratch / "Bộ công cụ 🐯"
    bundle.rename(relocated)
    cli = relocated / "bin" / name
    assert command(cli, 0, "--version").strip() == expected_version
    assert "gate <reference.tac>" in command(cli, 0, "--help")
    assert "Usage:" in command(cli, 2, "unknown")

    source = project / "indexed"
    (source / "pkg").mkdir(parents=True)
    (source / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (source / "pkg" / "a.py").write_text("from pkg import b\n", encoding="utf-8")
    (source / "pkg" / "b.py").write_text("x = 1\n", encoding="utf-8")
    assert json.loads(command(cli, 0, "scan", source))["totals"]["files"] == 3
    # A set TIGRGRAPH must name a tigrgraph 0.1.x executable.
    if env.get("TIGRGRAPH"):
        report = json.loads(command(cli, 0, "graph", "build", source, "--state", "graph-state"))
        assert report["nodes"] == 4 and report["edgeKinds"]["IMPORTS"] == 2
        impact = json.loads(command(cli, 0, "graph", "impact", "--state", "graph-state", "file:pkg/b.py"))
        assert "file:pkg/a.py" in [item["key"] for item in impact["impacted"]]
    else:
        assert "TigrGraph" in command(cli, 2, "graph", "build", source, "--state", "graph-state")

    inputs = project / "cases.json"
    for recording, argument in [("reference.tac", "original"), ("matching.tac", "original"), ("regressed.tac", "changed")]:
        inputs.write_text(json.dumps({"cases": [{"id": "argv", "argv": [argument], "stdin": [0, 255]}]}), encoding="utf-8")
        assert "passed 1 cases" in command(cli, 0, "record", capture, inputs, recording, "5000")
    assert "passed 1 cases" in command(cli, 0, "replay", capture, "reference.tac", "5000")
    assert "argv" in command(cli, 1, "diff", "reference.tac", "regressed.tac")

    if original_library is not None:
        verify_library_commands(cli, original_library, candidate_library, project, env)
    exercise(relocated, cli, fixture, project, env=env, library_records=original_library is not None, go_oracle=go_oracle)
    print("PASS exact ZIP payload, relocated CLI and plugin with empty runtime PATH")


if __name__ == "__main__":
    main(*(Path(value).resolve() for value in sys.argv[1:]))
