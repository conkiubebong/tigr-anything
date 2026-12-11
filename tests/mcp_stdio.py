"""Exercise the native server over live stdio and compare its tools with the CLI."""

import json
from pathlib import Path
from queue import Queue
import shutil
import subprocess
import sys
from threading import Thread


def messages(stream, output):
    for line in stream:
        output.put(json.loads(line))
    output.put(None)


def exercise(plugin_root, cli, fixture, scratch, env=None):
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
        assert [tool["name"] for tool in tools] == ["analyze_rust", "diff_recordings"]

        cli_analysis = subprocess.check_output([cli, "analyze-rust", str(unicode_crate)], cwd=scratch, env=env)
        analyzed = result("port-🐯", "analyze_rust", {"root": str(unicode_crate)})
        assert analyzed["structuredContent"]["report"] == "\n".join(cli_analysis.decode().splitlines())
        assert "start src/wallet/limits.rs" in analyzed["content"][0]["text"]
        assert result(5, "analyze_rust", {"root": str(unicode_crate), "entry": 123})["isError"]
        assert result(6, "analyze_rust", {"root": str(unicode_crate), "entry": "../outside.rs"})["isError"]
        assert result(7, "analyze_rust", {"root": str(unicode_crate)})["content"] == analyzed["content"]

        for candidate, expected in (("matching.tac", 0), ("regressed.tac", 1)):
            native = subprocess.run([cli, "diff", "reference.tac", candidate], cwd=scratch, env=env, capture_output=True)
            assert native.returncode == expected, native
            response = result(8 + expected, "diff_recordings", {"reference": "reference.tac", "candidate": candidate})
            assert response["structuredContent"]["matched"] == (expected == 0)
            assert response["structuredContent"]["report"] == "\n".join(native.stdout.decode().splitlines())
        assert result(10, "diff_recordings", {"reference": "reference.tac", "candidate": "missing.tac"})["isError"]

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
