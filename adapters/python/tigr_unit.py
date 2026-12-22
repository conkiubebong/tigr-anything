#!/usr/bin/env python3
"""Port one Python, Go or Rust function to Tigr: bridge, record, diff, gate, enable, disable.

Exit status: 0 success, 1 the port or the recording does not pass, 2 usage or setup error.
Recording runs the original's real code. Work on a copy if it has side effects.
"""

import argparse
import ast
import contextlib
import copy
import hashlib
import importlib
import io
import json
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
for folder in (HERE, HERE.parent, HERE.parent / "go", HERE.parent / "rust"):
    sys.path.insert(0, str(folder))

import go_backend  # noqa: E402
import rust_backend  # noqa: E402
from host_common import Failure  # noqa: E402
from tigr_runtime import ERRORS, RANGES, BridgeError, Unit, in_domain  # noqa: E402

BACKENDS = {"go": go_backend, "rust": rust_backend}
LANGUAGES = {".py": "python", ".go": "go", ".rs": "rust"}

STUB_MARK = "tigr-anything:stub"
SCALARS = ("int", "float", "bool", "str")
TIGR_RESERVED = {"const", "enum", "extern", "match", "case", "struct", "mem", "callback"}


# ---- signature -------------------------------------------------------------

def parse_type(node, where):
    """Turn an annotation into a nested list such as ["list", ["int"]]."""
    if isinstance(node, ast.Constant) and node.value is None:
        return ["none"]
    if isinstance(node, ast.Name) and node.id in SCALARS:
        return [node.id]
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
        outer = node.value.id.lower()
        if outer == "list":
            return ["list", parse_type(node.slice, where)]
        if outer == "dict" and isinstance(node.slice, ast.Tuple) and len(node.slice.elts) == 2:
            key, value = node.slice.elts
            if isinstance(key, ast.Name) and key.id == "str":
                return ["dict", parse_type(value, where)]
    raise Failure(f"{where}: supported types are int, float, bool, str, list[T] and dict[str, T]")


def tigr_type(kind):
    if kind[0] == "list":
        return f"list[{tigr_type(kind[1])}]"
    if kind[0] == "dict":
        return f"dict[str, {tigr_type(kind[1])}]"
    return "None" if kind[0] == "none" else kind[0]


def find_function(module_path, name):
    source = module_path.read_text(encoding="utf-8-sig")
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node, ast.get_source_segment(source, node)
    raise Failure(f"{module_path.name} has no top-level function `{name}`")


def read_signature(module_path, name):
    node, _ = find_function(module_path, name)
    args = node.args
    if args.vararg or args.kwarg or args.kwonlyargs or node.decorator_list:
        raise Failure("*args, **kwargs, keyword-only parameters and decorators are not supported")
    if any(isinstance(item, (ast.Yield, ast.YieldFrom)) for item in ast.walk(node)):
        raise Failure("generators are not supported")
    parameters = []
    for arg in args.posonlyargs + args.args:
        if arg.arg in TIGR_RESERVED or arg.arg.startswith("_ta") or not arg.arg.isascii():
            raise Failure(f"parameter name `{arg.arg}` cannot be used in Tigr")
        if arg.annotation is None:
            raise Failure(f"parameter `{arg.arg}` needs a type annotation")
        kind = parse_type(arg.annotation, arg.arg)
        if kind == ["none"]:
            raise Failure(f"parameter `{arg.arg}` cannot be None")
        parameters.append([arg.arg, kind])
    if node.returns is None:
        raise Failure("the function needs a return annotation")
    return parameters, parse_type(node.returns, "return")


def signature_text(name, parameters, returns):
    inner = ", ".join(f"{p}: {tigr_type(k)}" for p, k in parameters)
    return f"tigr-unit/1 {name}({inner}) -> {tigr_type(returns)}"


# ---- generated Tigr ----------------------------------------------------------

def generate_bridge(name, parameters, returns):
    """Return bridge.tg: typed decoders, encoders and the three C exports."""
    helpers, decoders, encoders = [], {}, {}

    def decoder(kind):
        key = tigr_type(kind)
        if key in decoders:
            return decoders[key]
        fn = decoders[key] = f"_ta_dec{len(decoders)}"
        lines = [f"def {fn}(token: str) -> {key}:"]
        if kind[0] == "int":
            lines.append("    return int(token)")
        elif kind[0] == "float":
            lines.append("    return float(token)")
        elif kind[0] == "bool":
            lines.append('    return token == "true"')
        elif kind[0] == "str":
            lines.append("    return read_str(token)")
        elif kind[0] == "list":
            item = decoder(kind[1])
            lines += [f"    out: {key} = []", "    for part in read_list(token):",
                      f"        out.append({item}(part))", "    return out"]
        else:
            item = decoder(kind[1])
            lines += [f"    out: {key} = {{}}", "    parts: dict[str, str] = read_dict(token)",
                      "    for name in parts:", f"        out[name] = {item}(parts[name])", "    return out"]
        helpers.append("\n".join(lines))
        return fn

    def encoder(kind):
        key = tigr_type(kind)
        if key in encoders:
            return encoders[key]
        fn = encoders[key] = f"_ta_enc{len(encoders)}"
        lines = [f"def {fn}(value: {key}) -> str:"]
        if kind[0] == "int":
            lines.append("    return str(value)")
        elif kind[0] == "float":
            lines.append("    return write_float(value)")
        elif kind[0] == "bool":
            lines.append("    return write_bool(value)")
        elif kind[0] == "str":
            lines.append("    return write_str(value)")
        elif kind[0] == "list":
            item = encoder(kind[1])
            lines += ["    parts: list[str] = []", "    for item in value:",
                      f"        parts.append({item}(item))", '    return "[" + ",".join(parts) + "]"']
        else:
            item = encoder(kind[1])
            lines += ["    parts: list[str] = []", "    for name in value:",
                      f'        parts.append(write_str(name) + ":" + {item}(value[name]))',
                      '    return "{" + ",".join(parts) + "}"']
        helpers.append("\n".join(lines))
        return fn

    body = ["def _ta_run(request: str) -> str:", "    tokens: list[str] = read_list(request)"]
    after = []
    for index, (_, kind) in enumerate(parameters):
        body.append(f"    a{index}: {tigr_type(kind)} = {decoder(kind)}(tokens[{index}])")
        after.append(f"{encoder(kind)}(a{index})")
    joined = ' + "," + '.join(after)
    after_expr = f'"[" + {joined} + "]"' if after else '"[]"'
    call = f"_ta_port({', '.join(f'a{i}' for i in range(len(parameters)))})"
    body.append("    try:")
    if returns == ["none"]:
        body += [f"        {call}", '        return "{\\"ok\\":null,\\"after\\":" + ' + after_expr + ' + "}"']
    else:
        body += [f"        value: {tigr_type(returns)} = {call}",
                 '        return "{\\"ok\\":" + ' + encoder(returns) + '(value) + ",\\"after\\":" + '
                 + after_expr + ' + "}"']
    # Subclasses first: NotImplementedError is a RuntimeError.
    for kind in ("ValueError", "TypeError", "KeyError", "IndexError", "OverflowError",
                 "ZeroDivisionError", "NotImplementedError", "RuntimeError", "Exception"):
        message = '""' if kind == "KeyError" else "str(error)"
        body += [f"    except {kind} as error:",
                 f'        return write_error("{kind}", {message}, {after_expr})']

    contract = signature_text(name, parameters, returns)
    return "\n".join([
        '"""Generated by tigr-anything. Edit port.tg, not this file."""',
        "",
        "from bridge_codec import read_dict, read_list, read_str, read_text, write_bool, write_error, write_float, write_str, write_text",
        f"from port import {name} as _ta_port",
        "",
        f'_TA_CONTRACT: str = "{contract}"',
        '_ta_reply: str = ""',
        "",
        "\n\n".join(helpers),
        "",
        "\n".join(body),
        "",
        '@callback("C")',
        "def ta_contract(output: int, capacity: int) -> int:",
        "    return write_text(output, capacity, _TA_CONTRACT)",
        "",
        '@callback("C")',
        "def ta_call(input: int, size: int) -> int:",
        "    global _ta_reply",
        "    _ta_reply = _ta_run(read_text(input, size))",
        "    return len(_ta_reply)",
        "",
        '@callback("C")',
        "def ta_read(output: int, capacity: int) -> int:",
        "    return write_text(output, capacity, _ta_reply)",
        "",
    ])


def stub(name, parameters, returns, original, host):
    note = ""
    if host.get("fallible"):
        note = "# Where the original returns an error, raise ValueError(<the same message>).\n"
    quoted = "\n".join("#   " + line for line in original.splitlines())
    inner = ", ".join(f"{p}: {tigr_type(k)}" for p, k in parameters)
    return (
        f"# Port of this function. Replace the body below.\n#\n{quoted}\n#\n{note}"
        "# Raise what the original raises: a runtime fault has its own message (and ends the\n"
        "# host process when built by a compiler older than DaoMai 0.2.4).\n\n"
        f"def {name}({inner}) -> {tigr_type(returns)}:\n"
        f'    raise NotImplementedError("{STUB_MARK}")\n'
    )


# ---- unit folder -------------------------------------------------------------

def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def digest(text):
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def load_unit(folder):
    folder = Path(folder).resolve()
    if not (folder / "unit.json").is_file():
        raise Failure(f"{folder} is not a unit folder (no unit.json)")
    unit = Unit(folder)
    contract = unit.contract
    module_path = (folder / contract["module"]).resolve()
    if not module_path.is_file():
        raise Failure(f"original module is missing: {module_path}")
    return folder, contract, module_path


def describe(language, module_path, name):
    """Parameters, return type, host details and source text of the original."""
    if language != "python":
        return BACKENDS[language].parse(module_path, name)
    parameters, returns = read_signature(module_path, name)
    return {"parameters": parameters, "returns": returns, "host": {},
            "original": find_function(module_path, name)[1]}


def source_digest(contract, module_path):
    return digest(describe(contract.get("language", "python"), module_path, contract["function"])["original"])


def command_bridge(args):
    module_path = Path(args.module).resolve()
    language = LANGUAGES.get(module_path.suffix)
    if not module_path.is_file() or not language:
        raise Failure(f"not a Python, Go or Rust source file: {module_path}")
    found = describe(language, module_path, args.function)
    parameters, returns, original = found["parameters"], found["returns"], found["original"]
    unit_name = re.sub(r"\W", "_", f"{module_path.stem}_{args.function}").lower()
    # A Rust unit sits beside Cargo.toml, outside the source tree.
    home = rust_backend._crate(module_path) if language == "rust" else module_path.parent
    folder = Path(args.out).resolve() if args.out else home / "tigr" / unit_name
    # An installed toolkit carries its own copy.
    json_dir = Path(args.json_module or os.environ.get("TIGR_JSON") or HERE.parents[1] / "modules" / "tigr-json")
    if not (json_dir / "tigr_json.tg").is_file():
        raise Failure("pass --json-module (or set TIGR_JSON) to a tigr-json source folder")
    folder.mkdir(parents=True, exist_ok=True)
    contract = {
        "language": language,
        "host": found["host"],
        "unit": unit_name,
        "module": os.path.relpath(module_path, folder).replace("\\", "/"),
        "function": args.function,
        "parameters": parameters,
        "returns": returns,
        "signature": signature_text(args.function, parameters, returns),
    }
    write(folder / "unit.json", json.dumps(contract, indent=2) + "\n")
    write(folder / "bridge.tg", generate_bridge(args.function, parameters, returns))
    write(folder / "tigr.toml",
          f'[package]\nname = "{unit_name}"\nversion = "0.1.0"\n\n[[lib]]\nname = "{unit_name}"\npath = "bridge.tg"\n')
    shutil.copyfile(HERE.parents[1] / "anything" / "wire" / "bridge_codec.tg", folder / "bridge_codec.tg")
    shutil.copyfile(json_dir / "tigr_json.tg", folder / "tigr_json.tg")
    for license_file in json_dir.glob("LICENSE*"):
        shutil.copyfile(license_file, folder / f"tigr_json.{license_file.name}")
    if language == "python":
        shutil.copyfile(HERE / "tigr_runtime.py", folder / "tigr_runtime.py")
    kept = (folder / "port.tg").exists()
    if not kept:
        write(folder / "port.tg", stub(args.function, parameters, returns, original, found["host"]))
    print(f"unit: {folder}")
    print(f"port: {folder / 'port.tg'}" + (" (kept your existing port)" if kept else " (write the Tigr code here)"))
    return 0


# ---- running the original ------------------------------------------------------

def import_original(module_path, name):
    """Import the module the way its package would, and return the function."""
    root, parts = module_path.parent, [module_path.stem]
    while (root / "__init__.py").is_file():
        parts.insert(0, root.name)
        root = root.parent
    sys.path.insert(0, str(root))
    os.environ["TIGR_ANYTHING_DISABLE"] = "1"
    module = importlib.import_module(".".join(parts))
    if Path(module.__file__).resolve() != module_path:
        raise Failure(f"importing {'.'.join(parts)} found {module.__file__} instead of {module_path}")
    return getattr(module, name)


def canon(value):
    """A comparison form that keeps types, float bits and dict order."""
    if type(value) is float:
        return ["float", repr(value)]
    if type(value) is list:
        return ["list", [canon(item) for item in value]]
    if type(value) is dict:
        return ["dict", [[key, canon(item)] for key, item in value.items()]]
    return [type(value).__name__, value]


def observe(function, arguments, returns):
    """Run the original once. Return (observation, None) or (None, why it cannot be kept)."""
    values = copy.deepcopy(arguments)
    out, err = io.StringIO(), io.StringIO()
    observation = {}
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            result = function(*values)
        except Exception as error:  # the exception is the behavior being recorded
            name = type(error).__name__
            if ERRORS.get(name) is not type(error):
                return None, f"raises {name}, which the bridge cannot raise"
            observation["error"] = name
            observation["message"] = "" if name == "KeyError" else str(error)
        else:
            # A float result may be inf or nan; those cross back even though inputs may not.
            if returns != ["float"] and not in_domain(result, returns, set()):
                return None, f"returned a value outside {tigr_type(returns)}"
            if returns == ["float"] and type(result) is not float:
                return None, "returned a value outside float"
            observation["ok"] = result
    observation["after"] = values
    observation["stdout"] = out.getvalue()
    observation["stderr"] = err.getvalue()
    return observation, None


def unordered(value):
    """Go and Rust maps have no order to preserve."""
    if type(value) is list:
        return [unordered(item) for item in value]
    if type(value) is dict:
        return {key: unordered(value[key]) for key in sorted(value)}
    return value


def same(expected, actual, contract):
    if contract.get("language", "python") != "python":
        kinds = [kind for _, kind in contract["parameters"]]
        expected, actual = (
            dict(observation,
                 after=[narrow(item, kind) for item, kind in zip(observation["after"], kinds)],
                 **({"ok": narrow(observation["ok"], contract["returns"])} if "ok" in observation else {}))
            for observation in (expected, actual))
        # Only arguments the caller can see changing are compared after the call.
        observed = contract["host"]["observed"]
        expected, actual = (
            {key: unordered(value) if key != "after" else
             [unordered(item) for item, seen in zip(value, observed) if seen]
             for key, value in observation.items()}
            for observation in (expected, actual))
    for key in ("error", "message", "stdout", "stderr"):
        if expected.get(key) != actual.get(key):
            return key
    if ("ok" in expected) != ("ok" in actual):
        return "return"
    if "ok" in expected and canon(expected["ok"]) != canon(actual["ok"]):
        return "return"
    if canon(expected["after"]) != canon(actual["after"]):
        return "arguments after the call"
    return None


# ---- inputs --------------------------------------------------------------------

EDGES = {
    "int": [0, 1, -1, 2, 7, 10, 100, -100, 2147483647],
    "float": [0.0, -0.0, 1.0, -1.5, 0.1, 100.0, 1e-9, 1e12],
    "bool": [False, True],
    "str": ["", "a", " ", "abc", "Hello World", "a,b,,c", "tiếng Việt", "😀", "line\nbreak", '"q"\\', "123", "-5"],
}


def single(value):
    """`value` rounded to a 32-bit float."""
    try:
        return struct.unpack("f", struct.pack("f", value))[0]
    except OverflowError:
        return float("inf") if value > 0 else float("-inf")


def narrow(value, kind):
    """Round the values a 32-bit float original would hold."""
    if kind[0] == "float" and len(kind) > 1 and isinstance(value, (int, float)):
        return single(value)
    if kind[0] == "list" and type(value) is list:
        return [narrow(item, kind[1]) for item in value]
    if kind[0] == "dict" and type(value) is dict:
        return {key: narrow(item, kind[1]) for key, item in value.items()}
    return value


def sample(kind, rng, depth=0):
    name = kind[0]
    if len(kind) > 1 and name == "int":
        low, high = RANGES[kind[1]]
        if rng.random() < 0.6:
            return rng.choice([max(low, min(high, edge)) for edge in EDGES["int"]] + [low, min(high, 255)])
        return rng.randint(max(low, -1000), min(high, 1000))
    if len(kind) > 1 and name == "float":
        return single(sample(["float"], rng, depth))
    if name in SCALARS and rng.random() < 0.6:
        return rng.choice(EDGES[name])
    if name == "int":
        return rng.randint(-1000, 1000)
    if name == "float":
        return rng.uniform(-1000, 1000)
    if name == "bool":
        return rng.random() < 0.5
    if name == "str":
        return "".join(rng.choice("abcXYZ019 ,.-_é") for _ in range(rng.randint(0, 12)))
    size = rng.choice([0, 1, 2, 3, 5, 8]) if depth < 2 else rng.choice([0, 1, 2])
    if name == "list":
        return [sample(kind[1], rng, depth + 1) for _ in range(size)]
    return {sample(["str"], rng): sample(kind[1], rng, depth + 1) for _ in range(size)}


def generated(parameters, count, seed):
    rng = random.Random(seed)
    return [[sample(kind, rng) for _, kind in parameters] for _ in range(count)]


def observe_twice(folder, contract, module_path, inputs, timeout):
    """Return (first, why-not) for each input, from two runs of the original."""
    if not inputs:
        return []
    if contract.get("language", "python") == "python":
        function = import_original(module_path, contract["function"])
        runs = [[observe(function, arguments, contract["returns"]) for arguments in inputs] for _ in range(2)]
    else:
        backend = BACKENDS[contract["language"]]
        runs = []
        for _ in range(2):
            rows = backend.observe(folder, contract, module_path, inputs, timeout)
            runs.append([(None, row["drop"]) if "drop" in row else (row, None) for row in rows])
    results = []
    for (first, why), (second, again) in zip(*runs):
        why = why or again
        if not why and same(first, second, contract):
            why = "result differs between two runs"
        results.append((first, why))
    return results


def record_cases(folder, contract, module_path, inputs, timeout):
    """Run each input twice; keep stable observations and say why others were dropped."""
    parameters = contract["parameters"]
    cases, dropped, seen, accepted = [], {}, set(), []
    for arguments in inputs:
        key = json.dumps(arguments, ensure_ascii=True)
        if key in seen:
            continue
        seen.add(key)
        domain = set()
        if len(arguments) != len(parameters) or not all(
            in_domain(value, kind, domain) for value, (_, kind) in zip(arguments, parameters)
        ):
            dropped["input does not match the signature"] = dropped.get("input does not match the signature", 0) + 1
            continue
        accepted.append(arguments)
    for arguments, (first, why) in zip(accepted, observe_twice(folder, contract, module_path, accepted, timeout)):
        if why:
            dropped[why] = dropped.get(why, 0) + 1
            continue
        cases.append({"args": arguments, "expected": first})
    return cases, dropped


def command_record(args):
    folder, contract, module_path = load_unit(args.unit)
    inputs = []
    if args.inputs:
        for number, line in enumerate(Path(args.inputs).read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, list):
                raise Failure(f"{args.inputs}:{number}: each line is a JSON array of arguments")
            inputs.append(value)
    inputs += generated(contract["parameters"], args.count, args.seed)
    cases, dropped = record_cases(folder, contract, module_path, inputs, args.timeout)
    for why, count in dropped.items():
        print(f"dropped {count}: {why}")
    if not cases:
        print("nothing recorded")
        return 1
    header = {"source": source_digest(contract, module_path),
              "signature": contract["signature"], "dropped": sum(dropped.values())}
    write(folder / "cases.jsonl",
          "".join(json.dumps(row, ensure_ascii=True) + "\n" for row in [header] + cases))
    raised = sum("error" in case["expected"] for case in cases)
    print(f"recorded {len(cases)} cases ({raised} raise)")
    return 0


def read_cases(folder, contract, module_path):
    path = folder / "cases.jsonl"
    if not path.is_file():
        raise Failure("no recording: run `record` first")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    header, cases = rows[0], rows[1:]
    if header["signature"] != contract["signature"]:
        raise Failure("the recording is for another signature: run `record` again")
    stale = header["source"] != source_digest(contract, module_path)
    return header, cases, stale


# ---- building and replaying ----------------------------------------------------

def build(folder, contract, daomai):
    bundled = HERE.parents[1] / "daomai" / ("daomai.exe" if sys.platform == "win32" else "daomai")
    compiler = (daomai or os.environ.get("DAOMAI")
                or (str(bundled) if bundled.is_file() else shutil.which("daomai")))
    if not compiler:
        raise Failure("pass --daomai (or set DAOMAI) to the DaoMai executable")
    found = describe(contract.get("language", "python"), (folder / contract["module"]).resolve(),
                     contract["function"])
    if (found["parameters"], found["returns"], found["host"]) != (
        contract["parameters"], contract["returns"], contract.get("host", {})
    ):
        raise Failure("the original's signature changed: run `bridge` again")
    library = Unit(folder).library_path
    library.unlink(missing_ok=True)
    result = subprocess.run([compiler, "build", f"--lib={contract['unit']}", "--release"],
                            cwd=folder, capture_output=True, text=True, errors="replace", timeout=600)
    if result.returncode != 0 or not library.is_file():
        print((result.stdout + result.stderr).strip())
        return False
    return True


def worker(folder, cases_path, results_path, start):
    """Replay cases through the real wrapper path. A port fault ends this process only."""
    unit = Unit(folder)
    unit.load()
    cases = [json.loads(line) for line in Path(cases_path).read_text(encoding="utf-8").splitlines()]
    with open(results_path, "a", encoding="utf-8") as results:
        for index in range(start, len(cases)):
            values = copy.deepcopy(cases[index]["args"])
            observation = {}
            with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
                sys.stdout.flush()
                sys.stderr.flush()
                saved = os.dup(1), os.dup(2)
                os.dup2(out.fileno(), 1)
                os.dup2(err.fileno(), 2)
                try:
                    observation["ok"] = unit.invoke(values)
                except BridgeError:
                    raise
                except Exception as error:
                    name = type(error).__name__
                    observation["error"] = name
                    observation["message"] = "" if name == "KeyError" else str(error)
                finally:
                    os.dup2(saved[0], 1)
                    os.dup2(saved[1], 2)
                    os.close(saved[0])
                    os.close(saved[1])
                for key, stream in (("stdout", out), ("stderr", err)):
                    stream.seek(0)
                    observation[key] = stream.read().decode("utf-8", "replace").replace("\r\n", "\n")
            observation["after"] = values
            results.write(json.dumps(observation, ensure_ascii=True) + "\n")
            results.flush()


def replay(folder, cases, timeout):
    """Return one (case, problem) pair for every case the port does not match."""
    failures = []
    contract = json.loads((folder / "unit.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as scratch:
        cases_path, results_path = Path(scratch, "cases"), Path(scratch, "results")
        write(cases_path, "".join(json.dumps(case, ensure_ascii=True) + "\n" for case in cases))
        done, crashes = 0, 0
        while done < len(cases):
            results_path.write_text("", encoding="utf-8")
            try:
                result = subprocess.run(
                    [sys.executable, "-B", str(Path(__file__).resolve()), "_worker",
                     str(folder), str(cases_path), str(results_path), str(done)],
                    capture_output=True, timeout=timeout)
                reason = result.stderr.decode("utf-8", "replace").strip()[-300:] or f"exit {result.returncode}"
                status = result.returncode
            except subprocess.TimeoutExpired:
                reason, status = f"no answer within {timeout}s", -1
            rows = [json.loads(line) for line in results_path.read_text(encoding="utf-8").splitlines()]
            for offset, actual in enumerate(rows):
                case = cases[done + offset]
                channel = same(case["expected"], actual, contract)
                if channel:
                    failures.append((case, f"{channel}: expected {brief(case['expected'], channel)}, "
                                           f"got {brief(actual, channel)}"))
            done += len(rows)
            if done < len(cases):
                if status == 0 or "BridgeError" in reason:
                    raise Failure(f"replay stopped: {reason}")
                failures.append((cases[done], f"the port ended the process: {reason}"))
                done += 1
                crashes += 1
                if crashes >= 10:
                    failures += [(case, "not run after 10 crashes") for case in cases[done:]]
                    break
    return failures


def brief(observation, channel):
    key = {"return": "ok", "arguments after the call": "after"}.get(channel, channel)
    if key == "ok" and "ok" not in observation:
        return f"{observation['error']}({observation['message']!r})"
    return repr(observation.get(key))[:200]


def report(failures, total, show):
    for case, problem in failures[:show]:
        print(f"FAIL {json.dumps(case['args'], ensure_ascii=False)[:200]}\n     {problem}")
    if len(failures) > show:
        print(f"... and {len(failures) - show} more")
    print(f"{total - len(failures)}/{total} cases match")


def command_diff(args):
    folder, contract, module_path = load_unit(args.unit)
    _, cases, stale = read_cases(folder, contract, module_path)
    if stale:
        print("warning: the original changed after recording")
    if not build(folder, contract, args.daomai):
        return 1
    failures = replay(folder, cases, args.timeout)
    report(failures, len(cases), args.show)
    return 1 if failures else 0


def unit_digest(folder, contract, module_path):
    parts = [source_digest(contract, module_path), contract["signature"]]
    parts += [digest((folder / name).read_text(encoding="utf-8")) for name in ("port.tg", "bridge.tg", "cases.jsonl")]
    return digest("\n".join(parts))


def command_gate(args):
    folder, contract, module_path = load_unit(args.unit)
    (folder / "gate.json").unlink(missing_ok=True)
    header, cases, stale = read_cases(folder, contract, module_path)

    def check(name, passed, detail=""):
        print(f"{'ok  ' if passed else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
        return passed

    if not all([
        check("recording matches the current original", not stale),
        check("enough cases", len(cases) >= args.min_cases, f"{len(cases)} recorded, {args.min_cases} required"),
        check("no dropped inputs", header["dropped"] <= args.allow_dropped,
              f"{header['dropped']} dropped, {args.allow_dropped} allowed"),
        check("port is not a stub", STUB_MARK not in (folder / "port.tg").read_text(encoding="utf-8")),
    ]):
        return 1
    if not check("native build", build(folder, contract, args.daomai)):
        return 1
    failures = replay(folder, cases, args.timeout)
    if failures:
        report(failures, len(cases), 5)
    if not check("recorded cases", not failures, f"{len(cases) - len(failures)}/{len(cases)}"):
        return 1
    # Inputs the port's author never saw.
    seed = random.SystemRandom().randrange(1 << 30)
    fresh, _ = record_cases(folder, contract, module_path,
                            generated(contract["parameters"], args.held_out, seed), args.timeout)
    failures = replay(folder, fresh, args.timeout)
    if failures:
        report(failures, len(fresh), 5)
    if not check("fresh inputs", not failures, f"{len(fresh) - len(failures)}/{len(fresh)}, seed {seed}"):
        return 1
    write(folder / "gate.json", json.dumps({"passed": unit_digest(folder, contract, module_path)}) + "\n")
    print("gate passed")
    return 0


# ---- enable / disable ------------------------------------------------------------

def markers(contract):
    return (f"# >>> tigr-anything {contract['unit']} (remove with `disable`)",
            f"# <<< tigr-anything {contract['unit']}")


def command_enable(args):
    folder, contract, module_path = load_unit(args.unit)
    gate = folder / "gate.json"
    if not gate.is_file() or json.loads(gate.read_text())["passed"] != unit_digest(folder, contract, module_path):
        print("refused: run `gate` and pass it for the current port, recording and original")
        return 1
    language = contract.get("language", "python")
    if language != "python":
        # Embed a copy of the gated build, so a later `diff` cannot change the application.
        built = Unit(folder).library_path
        if not built.is_file() and not build(folder, contract, args.daomai if hasattr(args, "daomai") else None):
            return 1
        library = folder / "enabled.dll"
        if library.is_file() and (folder / "enabled.json").is_file():
            print("already enabled")
            return 0
        shutil.copyfile(built, library)
        contract["library_hash"] = hashlib.sha256(library.read_bytes()).hexdigest()[:16]
        if not BACKENDS[language].enable(folder, contract, module_path, library):
            print("already enabled")
            return 0
        if language == "go":
            write(folder / "enabled.json", "{}\n")
        print(f"enabled: {contract['function']} in {module_path} now calls the Tigr port; rebuild the program")
        return 0
    begin, end = markers(contract)
    data = module_path.read_bytes()
    if begin.encode() in data:
        print("already enabled")
        return 0
    newline = "\r\n" if b"\r\n" in data else "\n"
    relative = os.path.relpath(folder, module_path.parent).replace("\\", "/")
    name, function = contract["unit"], contract["function"]
    block = [
        begin,
        "import importlib.util as _ta_util",
        "import pathlib as _ta_path",
        f"_ta_dir = _ta_path.Path(__file__).resolve().parent / {relative!r}",
        f"_ta_spec = _ta_util.spec_from_file_location({'_ta_' + name!r}, _ta_dir / 'tigr_runtime.py')",
        "_ta_runtime = _ta_util.module_from_spec(_ta_spec)",
        "_ta_spec.loader.exec_module(_ta_runtime)",
        f"{function} = _ta_runtime.Unit(_ta_dir).wrap({function})",
        end,
    ]
    separator = "" if data.endswith(b"\n") or not data else newline
    module_path.write_bytes(data + (separator + newline.join(block) + newline).encode("utf-8"))
    # Remember whether a newline was added, so `disable` restores the exact bytes.
    write(folder / "enabled.json", json.dumps({"added": len(separator)}) + "\n")
    print(f"enabled: {function} in {module_path} now calls the Tigr port")
    return 0


def command_disable(args):
    folder, contract, module_path = load_unit(args.unit)
    language = contract.get("language", "python")
    if language != "python":
        removed = BACKENDS[language].disable(folder, contract, module_path)
        for name in ("enabled.dll", "enabled.json"):
            (folder / name).unlink(missing_ok=True)
        print(f"disabled: {module_path} uses the original" if removed else "not enabled")
        return 0
    begin, end = markers(contract)
    data = module_path.read_bytes()
    start = data.find(begin.encode())
    if start < 0:
        print("not enabled")
        return 0
    stop = data.find(end.encode(), start)
    if stop < 0:
        raise Failure(f"closing marker is missing in {module_path}; remove the block by hand")
    stop += len(end)
    while data[stop:stop + 1] in (b"\r", b"\n"):
        stop += 1
        if data[stop - 1:stop] == b"\n":
            break
    state = folder / "enabled.json"
    if state.is_file():
        start -= json.loads(state.read_text())["added"]
        state.unlink()
    module_path.write_bytes(data[:start] + data[stop:])
    print(f"disabled: {module_path} uses the Python original")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["_worker"]:
        worker(argv[1], argv[2], argv[3], int(argv[4]))
        return 0
    parser = argparse.ArgumentParser(prog="tigr_unit", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    bridge = commands.add_parser("bridge", help="create the unit folder for one function")
    bridge.add_argument("module")
    bridge.add_argument("function")
    bridge.add_argument("--out")
    bridge.add_argument("--json-module")
    record = commands.add_parser("record", help="record what the original does")
    record.add_argument("unit")
    record.add_argument("--inputs", help="JSON lines, one array of arguments each")
    record.add_argument("--count", type=int, default=200, help="generated inputs (default 200)")
    record.add_argument("--seed", type=int, default=1)
    record.add_argument("--timeout", type=int, default=120)
    for name, text in (("diff", "build the port and replay the recording"), ("gate", "decide whether the port is done")):
        command = commands.add_parser(name, help=text)
        command.add_argument("unit")
        command.add_argument("--daomai")
        command.add_argument("--timeout", type=int, default=120)
        if name == "diff":
            command.add_argument("--show", type=int, default=10)
        else:
            command.add_argument("--min-cases", type=int, default=20)
            command.add_argument("--allow-dropped", type=int, default=0)
            command.add_argument("--held-out", type=int, default=200)
    commands.add_parser("enable", help="make the original call the port").add_argument("unit")
    commands.add_parser("disable", help="remove what enable added").add_argument("unit")
    args = parser.parse_args(argv)
    try:
        return globals()[f"command_{args.command}"](args)
    except (Failure, BridgeError, OSError, SyntaxError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
        sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
