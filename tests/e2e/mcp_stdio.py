"""Exercise the native server over live stdio and compare its tools with the CLI."""

import json
from pathlib import Path
from queue import Queue
import shutil
import struct
import subprocess
import sys
from threading import Thread

from go_tool_cli import verify_go_tools


def messages(stream, output):
    for line in stream:
        output.put(json.loads(line))
    output.put(None)


def write_cli_recording(path, stdout):
    """Write the small version-1 fixture used by the diff MCP checks."""
    data = bytearray(struct.pack("<II", 0x01434154, 1))
    name = "fixed"
    data += struct.pack("<I", len(name))
    data += b"".join(struct.pack("<I", ord(char)) for char in name)
    data += struct.pack("<I", 0)
    data += struct.pack("<I", 0)
    data += struct.pack("<I", 0)
    data += struct.pack("<I", len(stdout)) + bytes(stdout)
    data += struct.pack("<I", 0)
    path.write_bytes(data)


def exercise(plugin_root, cli, fixture, scratch, env=None, library_records=False, go_oracle=None):
    manifest = json.loads((plugin_root / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    skill = plugin_root / manifest["skills"] / "tigr-anything" / "SKILL.md"
    assert skill.read_text(encoding="utf-8").startswith("---\nname: tigr-anything\n")
    server_config = json.loads((plugin_root / manifest["mcpServers"]).read_text(encoding="utf-8"))
    command = server_config["mcpServers"]["tigr-anything"]
    bundled = command["command"].startswith("${PLUGIN_ROOT}/")
    if bundled:
        server = plugin_root / command["command"].removeprefix("${PLUGIN_ROOT}/")
        assert server.is_file(), command
    else:
        server = shutil.which(command["command"], path=str(scratch))
    assert server, command
    unicode_crate = scratch / "rust-🐯"
    shutil.copytree(fixture, unicode_crate, dirs_exist_ok=True)
    proc = subprocess.Popen(
        [server, *command["args"]], cwd=scratch, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    replies = Queue()
    thread = Thread(target=messages, args=(proc.stdout, replies), daemon=True)
    thread.start()

    def send(data):
        proc.stdin.write(data + b"\n")
        proc.stdin.flush()

    def request(ident, method, params=None):
        body = {"jsonrpc": "2.0", "id": ident, "method": method}
        if params is not None:
            body["params"] = params
        send(json.dumps(body).encode())
        response = replies.get(timeout=10)
        assert response["id"] == ident and response["jsonrpc"] == "2.0", response
        return response

    def result(ident, tool, arguments):
        return request(ident, "tools/call", {"name": tool, "arguments": arguments})["result"]

    try:
        assert request(1, "ping")["result"] == {}
        assert request(2, "tools/list")["error"]["code"] == -32002
        init = request("hello", "initialize", {
            "protocolVersion": "unsupported-test-version",
            "clientInfo": {"name": "owned-fixture", "version": "1"},
            "capabilities": {},
        })["result"]
        assert init["protocolVersion"] == "2025-06-18" and "tools" in init["capabilities"]
        if bundled:
            assert init["serverInfo"]["version"] == manifest["version"]
        send(b'{"jsonrpc":"2.0","method":"notifications/initialized"}')
        tools = request(3, "tools/list")["result"]["tools"]
        assert [tool["name"] for tool in tools] == ["analyze_rust", "analyze_go", "analyze_python", "rank_python_profile", "diff_recordings", "diff_library_recordings", "compiler_capabilities", "project_scan", "project_summary", "graph_build", "graph_query", "graph_impact", "symbol_list", "symbol_context", "context_packet"]
        assert tools[1]["inputSchema"]["required"] == ["root", "files"]
        assert tools[1]["annotations"]["readOnlyHint"] is True
        assert tools[2]["inputSchema"]["required"] == ["root", "files"]
        assert tools[3]["inputSchema"]["required"] == ["root", "files", "profile"]
        assert tools[3]["annotations"]["readOnlyHint"] is True
        compiler_caps = result(4, "compiler_capabilities", {})["structuredContent"]
        assert compiler_caps == {
            "compiler_probe": "daomai mcp --json",
            "mcp": True,
            "transport": "stdio",
            "feature": "mcp",
            "implies": ["ui-debug"],
            "ui_inspector": True,
            "server": "daomaiui.debug.mcp",
        }
        if go_oracle is not None:
            verify_go_tools(cli, fixture.parent / "go_project", scratch, go_oracle, result, env)

        cli_analysis = subprocess.check_output([cli, "analyze-rust", str(unicode_crate)], cwd=scratch, env=env)
        analyzed = result("port-🐯", "analyze_rust", {"root": str(unicode_crate)})
        assert analyzed["structuredContent"]["report"] == "\n".join(cli_analysis.decode().splitlines())
        assert "start src/wallet/limits.rs" in analyzed["content"][0]["text"]
        assert result(5, "analyze_rust", {"root": str(unicode_crate), "entry": 123})["isError"]
        assert result(6, "analyze_rust", {"root": str(unicode_crate), "entry": "../outside.rs"})["isError"]
        assert result(7, "analyze_rust", {"root": str(unicode_crate)})["content"] == analyzed["content"]

        python_root = scratch / "Python sources 🐯"
        shutil.copytree(fixture.parent / "python_port", python_root, dirs_exist_ok=True)
        paths = sorted(path.relative_to(python_root).as_posix() for path in python_root.rglob("*.py"))
        python_args = {"root": str(python_root), "files": paths[::-1]}
        response = result(20, "analyze_python", python_args)
        assert not response.get("isError"), response
        plan = response["structuredContent"]
        local = subprocess.check_output([cli, "analyze-python", str(python_root), *paths], cwd=scratch, env=env)
        assert plan["report"] == "\n".join(local.decode().splitlines()) == response["content"][0]["text"]
        assert plan["language"] == "python" and plan["entryPaths"] == ["app.py"] and plan["startHere"] == ["core.py"]
        groups = {group["id"]: group for group in plan["groups"]}
        assert len(groups) == 8 and groups["core.py"]["wave"] == 0 and groups["app.py"]["wave"] == 3
        assert groups["app.py"]["blockedDependency"] and groups["hazard.py"]["status"] == "blocked"
        assert groups["cycle_a.py"]["files"] == ["cycle_a.py", "cycle_b.py"]
        assert groups["cycle_a.py"]["dependsOn"] == ["core.py"]
        units = {unit["path"]: unit for unit in plan["units"]}
        assert len(units) == 11 and units["core.py"]["tests"] == ["tests/test_core.py"]
        assert units["unused.py"]["externalImports"] == ["requests"] and not units["unused.py"]["reachable"]
        assert units["app.py"]["standardImports"] == ["json"] and units["app.py"]["entry"]
        for group in groups.values():
            assert all(groups[dep]["wave"] < group["wave"] for dep in group["dependsOn"])

        src_root = scratch / "explicit source root"
        shutil.copytree(fixture.parent / "python_src_layout", src_root, dirs_exist_ok=True)
        helper = src_root / "src/helper.py"
        helper.write_text("raise RuntimeError('analysis must not execute this module')\n" + helper.read_text(encoding="utf-8"), encoding="utf-8")
        files = ["src/worker.py", "src/helper.py"]
        src_plan = result(21, "analyze_python", {
            "root": str(src_root), "files": files, "sourceRoot": "src", "entries": ["src/worker.py"],
        })["structuredContent"]
        local = subprocess.check_output(
            [cli, "analyze-python", str(src_root), "--source-root", "src", "--entry", "src/worker.py", *files],
            cwd=scratch, env=env,
        )
        assert src_plan["report"] == "\n".join(local.decode().splitlines())
        assert src_plan["entryPaths"] == ["src/worker.py"]
        assert src_plan["units"][1]["dependsOn"] == ["src/helper.py"]

        for index, overrides in enumerate((
            {"files": []}, {"files": "app.py"}, {"files": [0]}, {"files": ["../app.py"]},
            {"files": ["app.py", "app.py"]}, {"files": ["app.py\u0000"]},
            {"files": ["\napp.py"]}, {"sourceRoot": 3}, {"entries": ["absent.py"]},
            {"unknown": True}, {"files": ["app.py"] * 257},
        ), 30):
            error = result(index, "analyze_python", {**python_args, **overrides})
            assert error["isError"] and "structuredContent" not in error, error
        for args in ([], ["--source-root"], ["--source-root", "src", "--source-root", "src", "app.py"],
                     ["--entry", "absent.py", "app.py"], ["--bogus"], ["../app.py"]):
            invalid = subprocess.run([cli, "analyze-python", str(python_root), *args], cwd=scratch, env=env, capture_output=True)
            assert invalid.returncode == 2, invalid
        print("PASS Python CLI and MCP dependency graphs, source root, explicit entry and invalid paths")

        profiled = scratch / "profile sources"
        shutil.copytree(fixture.parent / "python_profile", profiled, dirs_exist_ok=True)
        stats = scratch / "profile.pstats"
        inventory = ["bench.py", "payload.py"]
        measured = subprocess.check_output([
            cli, "profile-python", sys.executable, profiled, stats, "10000",
            "--entry", "bench.py", *inventory, "--", profiled / "bench.py", "250000",
        ], cwd=scratch, env=env, timeout=20)
        expected_profile = json.loads(measured)
        original_stats = stats.read_bytes()
        profile_args = {"root": str(profiled), "files": inventory, "entries": ["bench.py"], "profile": str(stats)}
        profile_result = result(45, "rank_python_profile", profile_args)
        assert not profile_result.get("isError"), profile_result
        assert profile_result["structuredContent"] == expected_profile
        assert profile_result["structuredContent"]["candidates"][0]["name"] == "hot_loop"
        assert "payload.py:hot_loop" in profile_result["content"][0]["text"]
        assert stats.read_bytes() == original_stats

        malformed = scratch / "malformed.pstats"
        malformed.write_bytes(b"invalid pstats")
        (profiled / "another.py").write_text("def another():\n    return 1\n", encoding="utf-8")
        for index, overrides in enumerate((
            {"profile": ""}, {"profile": 7}, {"profile": "\u0000"}, {"profile": str(scratch / "missing.pstats")},
            {"profile": str(scratch)}, {"profile": str(malformed)}, {"files": []},
            {"files": ["another.py"], "entries": []}, {"extra": True},
        ), 46):
            response = result(index, "rank_python_profile", {**profile_args, **overrides})
            assert response["isError"] and "structuredContent" not in response, response
        assert result(55, "rank_python_profile", profile_args)["structuredContent"] == expected_profile
        print("PASS MCP profile report matches CLI, preserves saved stats and rejects invalid profile inputs")

        write_cli_recording(scratch / "reference.tac", [17, 0, 255])
        write_cli_recording(scratch / "matching.tac", [17, 0, 255])
        write_cli_recording(scratch / "regressed.tac", [17, 1, 255])

        for candidate, expected in (("matching.tac", 0), ("regressed.tac", 1)):
            native = subprocess.run([cli, "diff", "reference.tac", candidate], cwd=scratch, env=env, capture_output=True)
            assert native.returncode == expected, native
            response = result(8 + expected, "diff_recordings", {"reference": "reference.tac", "candidate": candidate})
            assert response["structuredContent"]["matched"] == (expected == 0)
            assert response["structuredContent"]["report"] == "\n".join(native.stdout.decode().splitlines())
        assert result(10, "diff_recordings", {"reference": "reference.tac", "candidate": "missing.tac"})["isError"]

        if library_records:
            for index, (candidate, expected) in enumerate((("library-matching.tal", 0), ("library-regressed.tal", 1)), 60):
                native = subprocess.run(
                    [cli, "diff-library", "library-reference.tal", candidate], cwd=scratch, env=env, capture_output=True
                )
                assert native.returncode == expected, native
                observed = result(index, "diff_library_recordings", {
                    "reference": "library-reference.tal", "candidate": candidate,
                })["structuredContent"]
                assert observed["matched"] == (expected == 0)
                assert observed["report"] == "\n".join(native.stdout.decode().splitlines())
            invalid = result(62, "diff_library_recordings", {
                "reference": "library-reference.tal", "candidate": "reference.tac",
            })
            assert invalid["isError"]
            print("PASS read-only MCP library comparison and typed diagnostics")

        assert request(11, "unknown")["error"]["code"] == -32601
        assert request(12, "tools/call", {"name": "unknown"})["error"]["code"] == -32602
        for invalid in (b"{}", b'{"jsonrpc":"2.0","method":"ping","id":1.5}', b"{", b"{}x", b"\xc0\x80", b"\x1a", b" " * 65537):
            send(invalid)
            assert replies.get(timeout=10)["error"]["code"] in (-32600, -32700)
        assert request(13, "ping")["result"] == {}
        print("PASS plugin launch, initialization, notification silence, tool schemas, Unicode, CLI parity, parse recovery and frame limits")
        proc.stdin.close()
        assert proc.wait(timeout=10) == 0, proc.stderr.read()
        assert proc.stderr.read() == b""
        assert replies.get(timeout=2) is None
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)


if __name__ == "__main__":
    args = [Path(item).resolve() for item in sys.argv[1:]]
    exercise(*args)
