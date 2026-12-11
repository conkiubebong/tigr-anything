"""A project-owned CLI with stable binary output and controlled regressions."""

import sys

mode, action, *args = sys.argv[1:]
data = sys.stdin.buffer.read()
if action == "echo":
    if len(args) != 2 or args[1] != "":
        raise SystemExit(98)
    sys.stdout.buffer.write(args[0].encode("utf-8") + b"\0" + data + b"\xff")
    if mode == "regressed":
        sys.stdout.buffer.write(b"!")
    raise SystemExit(0)
if action == "warn":
    sys.stderr.buffer.write(b"warning:\x00\xff")
    if mode == "regressed":
        sys.stderr.buffer.write(b"!")
    raise SystemExit(0)
if action == "invalid":
    raise SystemExit(8 if mode == "regressed" else 7)
raise SystemExit(99)
