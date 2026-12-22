"""Generate exact byte captures from the owned CLI fixture in a scratch directory."""

from pathlib import Path
import subprocess
import sys


def main():
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "echo_cli.py"
    phase, scratch_arg = sys.argv[1:]
    scratch = Path(scratch_arg)
    cases = [
        ("echo", ["echo", 'two "words" 🐯', ""], b"A\x00\xff"),
        ("warn", ["warn"], b""),
        ("invalid", ["invalid"], b""),
    ]
    if phase == "original":
        modes = ("original",)
    elif phase == "replay":
        modes = ("matching", "regressed")
        cases = [read_invocation(scratch, name) for name, _, _ in cases]
    else:
        raise SystemExit("Expected original or replay")
    for mode in modes:
        for name, args, data in cases:
            result = subprocess.run(
                [sys.executable, str(fixture), mode, *args],
                input=data,
                capture_output=True,
                timeout=10,
            )
            prefix = scratch / f"{mode}-{name}"
            prefix.with_suffix(".stdout").write_bytes(result.stdout)
            prefix.with_suffix(".stderr").write_bytes(result.stderr)
            prefix.with_suffix(".exit").write_text(str(result.returncode), encoding="ascii")
    print(f"Captured {len(modes) * len(cases)} fixture invocations for {phase}")


def read_invocation(scratch, name):
    prefix = scratch / f"input-{name}"
    count = int(prefix.with_suffix(".count").read_text(encoding="ascii"))
    args = [
        prefix.with_suffix(f".arg-{idx}").read_bytes().decode("utf-8")
        for idx in range(count)
    ]
    return name, args, prefix.with_suffix(".stdin").read_bytes()


if __name__ == "__main__":
    main()
