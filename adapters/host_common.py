"""Source scanning and driver output shared by the Go and Rust adapters."""

import json
import re
import subprocess

BEGIN, END = b"\x01B\n", b"\x01E\n"


class Failure(Exception):
    """A usage or setup problem, reported without a traceback."""


def blank_code(source, rust):
    """Replace comments and string contents with spaces, keeping every position."""
    out = list(source)
    i, size = 0, len(source)

    def blank(start, stop):
        for index in range(start, min(stop, size)):
            if out[index] != "\n":
                out[index] = " "

    while i < size:
        two = source[i:i + 2]
        if two == "//":
            stop = source.find("\n", i)
            stop = size if stop < 0 else stop
        elif two == "/*":
            depth, stop = 1, i + 2
            while stop < size and depth:
                if source[stop:stop + 2] == "*/":
                    depth, stop = depth - 1, stop + 2
                elif rust and source[stop:stop + 2] == "/*":
                    depth, stop = depth + 1, stop + 2
                else:
                    stop += 1
        elif rust and re.compile(r'(?<!\w)b?r(#*)"').match(source, i):
            opening = re.compile(r'b?r(#*)"').match(source, i)
            closing = '"' + opening.group(1)
            found = source.find(closing, opening.end())
            stop = size if found < 0 else found + len(closing)
        elif source[i] == "`" and not rust:
            found = source.find("`", i + 1)
            stop = size if found < 0 else found + 1
        elif source[i] == '"' or (source[i] == "'" and (not rust or source[i + 1:i + 2] == "\\"
                                                        or source[i + 2:i + 3] == "'")):
            stop = i + 1
            while stop < size and source[stop] != source[i]:
                stop += 2 if source[stop] == "\\" else 1
            stop += 1
        else:
            i += 1
            continue
        blank(i, stop)
        i = stop
    return "".join(out)


def closing(code, start):
    """The index of the bracket that closes the one at `start`."""
    pairs = {"(": ")", "{": "}", "[": "]", "<": ">"}
    opening, wanted, depth = code[start], pairs[code[start]], 0
    for index in range(start, len(code)):
        if code[index] == opening:
            depth += 1
        elif code[index] == wanted and not (wanted == ">" and code[index - 1] == "-"):
            depth -= 1
            if depth == 0:
                return index
    raise Failure("unbalanced brackets in the source")


def split_top(text):
    """Split at commas that are outside every bracket."""
    parts, depth, start = [], 0, 0
    for index, character in enumerate(text):
        if character in "([{<":
            depth += 1
        elif character in ")]}>" and not (character == ">" and text[index - 1] == "-"):
            depth -= 1
        elif character == "," and depth == 0:
            parts.append(text[start:index])
            start = index + 1
    parts.append(text[start:])
    return [part.strip() for part in parts if part.strip()]


def top_level(code, position):
    """Whether `position` is outside every brace, so the function is not a method or nested."""
    return code.count("{", 0, position) == code.count("}", 0, position)


def run(command, cwd, env=None, timeout=900):
    """Run a toolchain step and report its output when it fails."""
    try:
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Failure(f"{command[0]} did not finish within {timeout}s") from None
    if result.returncode != 0:
        text = (result.stdout + result.stderr).decode("utf-8", "replace").strip()
        raise Failure(f"{command[0]} failed:\n{text[-4000:]}")
    return result


def sections(output):
    """The text each case printed, between the driver's markers."""
    parts = output.replace(b"\r\n", b"\n").split(BEGIN)[1:]
    return [part.split(END)[0].decode("utf-8", "replace") for part in parts]


def observations(results_path, process, count):
    """Join the driver's result lines with what each case printed."""
    rows = []
    if results_path.is_file():
        rows = [json.loads(line) for line in results_path.read_text(encoding="utf-8").splitlines()]
    if len(rows) != count:
        text = process.stderr.decode("utf-8", "replace").strip()
        raise Failure(f"the original stopped after {len(rows)} of {count} inputs "
                      f"(exit {process.returncode}):\n{text[-2000:]}")
    for row, out, err in zip(rows, sections(process.stdout), sections(process.stderr)):
        if "drop" not in row:
            row["stdout"], row["stderr"] = out, err
    return rows
