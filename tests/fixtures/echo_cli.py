"""A project-owned CLI with stable binary output and controlled regressions."""

import sys
import time

mode, action, *args = sys.argv[1:]
data = sys.stdin.buffer.read()
if mode == "process":
    if action == "exit127":
        raise SystemExit(127)
    if action == "wait":
        time.sleep(10)
        raise SystemExit(89)
    if action != "check" or args != [
        "", "two words", 'a"b', 'x\\"y', "trailing\\",
        "🐯", "\t", "a&b; | > $(literal)",
    ]:
        sys.stderr.buffer.write(repr(args).encode("utf-8"))
        raise SystemExit(90)
    sys.stdout.buffer.write(b"\x00\xff" + data)
    sys.stderr.buffer.write(data[::-1] + b"\xfe\x00")
    raise SystemExit(7)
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
