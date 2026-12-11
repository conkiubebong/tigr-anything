"""A project-owned CLI with stable binary output and controlled regressions."""

import os
from pathlib import Path
import subprocess
import sys
import time

mode, action, *args = sys.argv[1:]
data = sys.stdin.buffer.read()
if mode == "tree":
    scenario, ready, done = args
    command = [sys.executable, __file__, "tree"]
    if action == "start":
        subprocess.Popen([*command, "middle", *args], stdin=subprocess.DEVNULL)
        deadline = time.monotonic() + 3
        while not Path(ready).exists():
            if time.monotonic() >= deadline:
                raise SystemExit(93)
            time.sleep(0.005)
        Path(ready + ".parent").write_text(str(os.getpid()), encoding="ascii")
        raise SystemExit(23)
    if action == "middle":
        options = {}
        if scenario == "detach":
            if os.name == "posix":
                options["start_new_session"] = True
            else:
                options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        subprocess.Popen([*command, "leaf", *args], stdin=subprocess.DEVNULL, **options)
        raise SystemExit(0)
    if action == "leaf":
        Path(ready).write_text(str(os.getpid()), encoding="ascii")
        time.sleep(0.2 if scenario == "finish" else 2)
        Path(done).write_bytes(b"completed")
        sys.stdout.buffer.write(b"leaf\x00\xff")
        raise SystemExit(0)
    raise SystemExit(94)
if mode == "unstable":
    counter = Path(args[0])
    text = "second" if counter.exists() else "first"
    counter.write_text(text, encoding="ascii")
    print(text)
    raise SystemExit(0)
if mode == "stalled" and action == "echo":
    time.sleep(10)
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
