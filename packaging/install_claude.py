"""Install Tigr Anything for Claude Code from this checkout.

Builds the CLI and MCP server, assembles a plugin with the Skill, the Python adapter and a
private copy of DaoMai, and registers it for the current user. Run it again to update.
"""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
# An embedded Python does not add the script's folder by itself.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_portable import SOURCE, _bundle, host  # noqa: E402

NAME = "tigr-anything"
MARKET = "tigr-local"
VERSION = json.loads((SOURCE / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
MINIMUM_DAOMAI = (0, 2, 4)


def default_root():
    """The per-user folder that holds the local plugin marketplace."""
    if sys.platform == "win32":
        return Path(os.environ["LOCALAPPDATA"]) / "Programs" / NAME
    return Path.home() / ".local" / "share" / NAME


def check_compiler(daomai):
    """Library runtime faults must raise, which needs DaoMai 0.2.4 or later."""
    text = subprocess.check_output([str(daomai), "--version"], text=True).strip()
    version = tuple(int(part) for part in text.split()[-1].split("."))
    if version < MINIMUM_DAOMAI or not (daomai.parent / "rt").is_dir():
        raise ValueError(f"need DaoMai 0.2.4 or later with its rt folder, found {text}")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def clear(folder):
    """Empty an earlier install. Windows cannot delete a running server, but it can rename it."""
    for path in sorted(folder.rglob("*"), key=lambda item: -len(item.parts)):
        try:
            path.rmdir() if path.is_dir() else path.unlink()
        except PermissionError:
            path.replace(path.with_name(f"{path.name}.old-{os.getpid()}"))
        except OSError:
            if not path.is_dir():
                raise


def assemble(args, root):
    """Write the plugin and its marketplace under root, replacing an earlier install."""
    target, platform_dir, suffix = host()
    plugin = root / "plugin"
    if plugin.exists() and any(plugin.iterdir()) and not (root / ".claude-plugin" / "marketplace.json").is_file():
        raise ValueError(f"{plugin} exists and is not an earlier install")
    with tempfile.TemporaryDirectory(prefix="tigr-install-") as work:
        build = argparse.Namespace(version=VERSION, daomai=args.daomai, modules=args.modules,
                                   runtime=args.daomai.parent)
        members = _bundle(build, target, platform_dir, suffix, Path(work))
    if plugin.exists():
        clear(plugin)
    for name, content in members.items():
        if name.startswith(".codex-plugin/") or name in (".mcp.json", "bundle.json"):
            continue
        path = plugin / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        if name.startswith("bin/"):
            path.chmod(0o755)

    for relative in ("adapters/host_common.py", "adapters/python/tigr_unit.py", "adapters/python/tigr_runtime.py",
                     "adapters/go/go_backend.py", "adapters/go/codec.go", "adapters/go/shim.go",
                     "adapters/rust/rust_backend.py", "adapters/rust/codec.rs", "adapters/rust/shim.rs",
                     "anything/wire/bridge_codec.tg"):
        (plugin / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE / relative, plugin / relative)
    json_folder = plugin / "modules" / "tigr-json"
    json_folder.mkdir(parents=True, exist_ok=True)
    for name in ("tigr_json.tg", "LICENSE"):
        shutil.copyfile(args.json_module / name, json_folder / name)
    compiler = plugin / "daomai"
    compiler.mkdir(exist_ok=True)
    shutil.copy2(args.daomai, compiler / ("daomai" + suffix))
    for name in ("rt", "LICENSES"):
        if (args.daomai.parent / name).is_dir():
            shutil.copytree(args.daomai.parent / name, compiler / name, dirs_exist_ok=True)

    # The launcher pins the Python that ran this installer.
    if sys.platform == "win32":
        launcher = plugin / "bin" / "tigr-unit.cmd"
        launcher.write_text(f'@"{sys.executable}" -B "%~dp0..\\adapters\\python\\tigr_unit.py" %*\n',
                            encoding="utf-8", newline="\r\n")
    else:
        launcher = plugin / "bin" / "tigr-unit"
        launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" -B "$(dirname "$0")/../adapters/python/tigr_unit.py" "$@"\n',
                            encoding="utf-8", newline="\n")
        launcher.chmod(0o755)

    description = "Plan migrations to standalone Tigr and check a port against recorded original behavior."
    write_json(plugin / ".claude-plugin" / "plugin.json",
               {"name": NAME, "version": VERSION, "description": description})
    write_json(plugin / ".mcp.json", {"mcpServers": {NAME: {
        "command": "${CLAUDE_PLUGIN_ROOT}/bin/tigr-anything-mcp" + suffix, "args": []}}})
    write_json(root / ".claude-plugin" / "marketplace.json", {
        "name": MARKET, "owner": {"name": "tigr"},
        "plugins": [{"name": NAME, "source": "./plugin", "description": description}]})


def register(claude, root):
    """Replace any earlier registration, so Claude Code copies the new files."""
    def run(*command, required=True):
        subprocess.run([claude, "plugin", *command], check=required, capture_output=not required)

    run("validate", str(root / "plugin"))
    run("uninstall", f"{NAME}@{MARKET}", required=False)
    run("marketplace", "remove", MARKET, required=False)
    run("marketplace", "add", str(root))
    run("install", f"{NAME}@{MARKET}", "--scope", "user")


def main():
    """Parse the sources of the install, assemble it and register it."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--daomai", required=True, type=Path, help="DaoMai 0.2.4+ from an extracted release")
    parser.add_argument("--json-module", required=True, type=Path, help="tigr-json source folder for tigr-unit")
    parser.add_argument("--modules", required=True, type=Path, help="daomai modules directory for the CLI build")
    parser.add_argument("--claude", default=shutil.which("claude"), help="the Claude Code command")
    parser.add_argument("--root", type=Path, default=default_root())
    args = parser.parse_args()
    if not args.claude:
        parser.error("pass --claude: the claude command is not on PATH")
    try:
        args.daomai = args.daomai.resolve(strict=True)
        args.json_module = args.json_module.resolve(strict=True)
        args.modules = args.modules.resolve(strict=True)
        root = args.root.resolve()
        check_compiler(args.daomai)
        assemble(args, root)
        register(args.claude, root)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")
    print(f"installed in {root}; start a new Claude Code session to use it")
    print(f"remove with: claude plugin uninstall {NAME}@{MARKET}")


if __name__ == "__main__":
    main()
