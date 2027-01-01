"""Run the original functions on cases.jsonl and print one canonical line per case."""

import importlib.util
import json
import sys


def text(value):
    return ",".join(str(ord(c)) for c in value)


def encode(value):
    if isinstance(value, str):
        return "s" + text(value)
    if isinstance(value, list):
        return "[" + ";".join(encode(item) for item in value)
    return str(value)


spec = importlib.util.spec_from_file_location("original", sys.argv[1])
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
with open(sys.argv[2], encoding="utf-8") as cases:
    for number, line in enumerate(cases):
        case = json.loads(line)
        try:
            result = encode(getattr(original, case["fn"])(*case["args"]))
        except (ValueError, ZeroDivisionError, IndexError) as error:
            result = "!" + type(error).__name__
        print(number, result)
