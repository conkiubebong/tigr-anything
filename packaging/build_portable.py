"""Build a native Tigr Anything CLI and MCP bundle for the current host."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile


SOURCE = Path(__file__).resolve().parents[1]
# Every Tigr module the native CLI and MCP server are built from.
MODULES = ("tigr_json", "tigr_fs", "tigr_win32", "tigr_xxhash")


def host():
    """Return the verified native target, platform path and executable suffix."""
    if platform.machine().lower() not in {"amd64", "x86_64"}:
        raise ValueError("only x64 hosts are supported")
    system = platform.system()
    if system == "Windows":
        return "windows-x64", "windows", ".exe"
    if system == "Linux":
        return "linux-x64", "linux", ""
    raise ValueError(f"unsupported build host: {system}")


def native_format(binary, target):
    """Reject a binary that does not match the bundle's documented architecture."""
    if target == "windows-x64":
        if binary[:2] == b"MZ" and len(binary) >= 64:
            offset, = struct.unpack_from("<I", binary, 60)
            if offset + 26 <= len(binary) and binary[offset:offset + 4] == b"PE\0\0":
                machine, = struct.unpack_from("<H", binary, offset + 4)
                optional_header, = struct.unpack_from("<H", binary, offset + 24)
                if machine == 0x8664 and optional_header == 0x20B:
                    return
    elif len(binary) >= 20 and binary[:6] == b"\x7fELF\x02\x01":
        machine, = struct.unpack_from("<H", binary, 18)
        if machine == 62:
            return
    raise ValueError(f"executable format does not match {target}")


def write_zip(path, members):
    """Write a stored archive with deterministic metadata and Unix file modes."""
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in sorted(members.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            mode = 0o100755 if name.startswith("bin/") else 0o100644
            info.external_attr = mode << 16
            archive.writestr(info, content)


def _json(values):
    return (json.dumps(values, sort_keys=True, indent=2) + "\n").encode()


def locked_modules():
    """Version and archive SHA-256 of each bundled module, from tigr.modules.lock."""
    text = (SOURCE / "tigr.modules.lock").read_text(encoding="utf-8")
    locked = {}
    for block in text.split("[[package]]")[1:]:
        fields = dict(re.findall(r'^(\w+) = "([^"]*)"', block, re.MULTILINE))
        locked[fields.get("name")] = fields
    missing = [name for name in MODULES if name not in locked]
    if missing:
        raise ValueError(f"tigr.modules.lock does not pin {', '.join(missing)}")
    return locked


def module_payload(folder):
    """Source digest and license files of one installed module."""
    if not folder.is_dir():
        raise FileNotFoundError(f"missing module {folder}; run daomai install")
    digest = hashlib.sha256()
    licenses = {}
    # Deeper files sort last here, so the license next to the sources wins over the root copy.
    files = sorted((path for path in folder.rglob("*") if path.is_file() and "__tgcache__" not in path.parts),
                   key=lambda path: (len(path.parts), path.relative_to(folder).as_posix()))
    for path in files:
        content = path.read_bytes()
        digest.update(path.relative_to(folder).as_posix().encode() + b"\0" + hashlib.sha256(content).digest())
        if path.name.startswith("LICENSE"):
            licenses[path.name] = content
    if not licenses:
        raise FileNotFoundError(f"missing license in {folder}")
    return digest.hexdigest(), licenses


def _build(compiler, source, runtime, entry, adapters, executable):
    arguments = [str(compiler), "build", entry, "--path", "."]
    for adapter in adapters:
        arguments.extend(["--path", adapter])
    arguments.extend(["--release", "-o", str(executable)])
    if runtime:
        arguments.extend(["--path", str(runtime)])
    subprocess.run(arguments, cwd=source, check=True)


def _bundle(args, target, platform_dir, suffix, work):
    src = work / "build"
    src.mkdir()
    for component in ("anything", "cli", "mcp"):
        shutil.copytree(SOURCE / component, src / component)
    # The lock file makes daomai search src/modules.
    shutil.copyfile(SOURCE / "tigr.modules.lock", src / "tigr.modules.lock")
    locked = locked_modules()
    modules = {}
    license_members = {}
    for name in MODULES:
        source_digest, licenses = module_payload(args.modules / name)
        shutil.copytree(args.modules / name, src / "modules" / name, ignore=shutil.ignore_patterns("__tgcache__"))
        modules[name] = {"version": locked[name]["version"], "archive_sha256": locked[name]["sha256"],
                         "source_sha256": source_digest}
        for file_name, content in licenses.items():
            license_members[f"licenses/{name.replace('_', '-')}/{file_name}"] = content
    (src / "anything/wire/toolkit_version.tg").write_text(
        f'TOOLKIT_VERSION: str = "{args.version}"\n', encoding="utf-8"
    )

    compiler_version = subprocess.check_output(
        [args.daomai, "--version"], cwd=work, text=True, encoding="utf-8"
    ).strip()
    source_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=SOURCE, text=True, encoding="utf-8"
    ).strip()
    cli = work / f"tigr-anything{suffix}"
    mcp = work / f"tigr-anything-mcp{suffix}"
    _build(args.daomai, src, args.runtime, "cli/native.tg",
           (f"cli/{platform_dir}", f"anything/scan/{platform_dir}"), cli)
    _build(args.daomai, src, args.runtime, "mcp/main.tg", (f"mcp/{platform_dir}",), mcp)

    manifest = json.loads((SOURCE / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    manifest["version"] = args.version
    mcp_config = json.loads((SOURCE / ".mcp.json").read_text(encoding="utf-8"))
    mcp_config["mcpServers"]["tigr-anything"]["command"] = "${PLUGIN_ROOT}/bin/" + mcp.name
    members = {
        ".codex-plugin/plugin.json": _json(manifest),
        ".mcp.json": _json(mcp_config),
        f"bin/{cli.name}": cli.read_bytes(),
        f"bin/{mcp.name}": mcp.read_bytes(),
        "LICENSE-APACHE": (SOURCE / "LICENSE-APACHE").read_bytes(),
        "LICENSE-MIT": (SOURCE / "LICENSE-MIT").read_bytes(),
        **license_members,
        "skills/tigr-anything/SKILL.md": (SOURCE / "skills/tigr-anything/SKILL.md").read_bytes(),
        "README.md": (SOURCE / "packaging/PORTABLE.md").read_bytes(),
    }
    for reference in sorted((SOURCE / "skills/tigr-anything/references").glob("*.md")):
        members["skills/tigr-anything/references/" + reference.name] = reference.read_bytes()
    native_format(members[f"bin/{cli.name}"], target)
    native_format(members[f"bin/{mcp.name}"], target)
    expected_version = "tigr-anything " + args.version
    actual_version = subprocess.check_output([cli, "--version"], cwd=work, text=True).strip()
    if actual_version != expected_version:
        raise ValueError(f"unexpected CLI identity: {actual_version}")
    members["bundle.json"] = _json({
        "name": "tigr-anything",
        "version": args.version,
        "target": target,
        "source_commit": source_commit,
        "compiler": compiler_version,
        "modules": modules,
        "files": {name: hashlib.sha256(content).hexdigest() for name, content in members.items()},
    })
    return members


def main():
    """Build both native entry points and publish one local archive."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--daomai", required=True, type=Path)
    parser.add_argument("--modules", required=True, type=Path,
                        help="modules directory that daomai install filled with the versions in tigr.modules.lock")
    parser.add_argument("--runtime", type=Path, help="additional native runtime search directory")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?", args.version):
        parser.error("--version must be a numeric version with an optional prerelease suffix")
    try:
        target, platform_dir, suffix = host()
        args.daomai = args.daomai.resolve(strict=True)
        args.modules = args.modules.resolve(strict=True)
        if args.runtime:
            args.runtime = args.runtime.resolve(strict=True)
        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=True)
        destination = output / f"tigr-anything-v{args.version}-{target}.zip"
        if destination.exists():
            raise FileExistsError(destination)
        with tempfile.TemporaryDirectory(prefix="pack-", dir=output) as directory:
            work = Path(directory)
            members = _bundle(args, target, platform_dir, suffix, work)
            stage = work / destination.name
            write_zip(stage, members)
            with zipfile.ZipFile(stage) as archive:
                if archive.testzip() is not None:
                    raise ValueError("archive checksum validation failed")
            data = stage.read_bytes()
            with destination.open("xb") as file:
                file.write(data)
        print(f"{hashlib.sha256(data).hexdigest()}  {destination.name}")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
