"""Rust side of the one-function porting loop: read the signature, run the original, wire the port.

Supported: free functions at the top level of a file in one crate, over i64, f64, bool, String,
&str, Vec, slices, HashMap<String, T> and BTreeMap<String, T>, returning T, Result<T, String>
or nothing. An Err is observed as ValueError with the same text. Only `&mut` arguments are
compared after the call. The enabled port runs on 64-bit Windows; other builds keep the original.
"""

import json
import os
from pathlib import Path
import re
import shutil
import tempfile

import host_common as common
from host_common import Failure

HERE = Path(__file__).resolve().parent
SCALARS = {"i64": ["int"], "isize": ["int"], "f64": ["float"], "f32": ["float", "f32"], "bool": ["bool"],
           "String": ["str"], "usize": ["int", "u64"],
           **{name: ["int", name] for name in ("i8", "i16", "i32", "u8", "u16", "u32", "u64")}}
RESERVED = {"const", "enum", "extern", "match", "case", "struct", "mem", "callback", "def", "class", "from", "in"}
SUFFIX = "_tigr_original"


def _kind(text):
    """The unit type of an owned Rust type."""
    text = re.sub(r"\s+", "", text)
    if text in SCALARS:
        return list(SCALARS[text])
    vector = re.fullmatch(r"(?:std::vec::)?Vec<(.*)>", text)
    if vector:
        return ["list", _kind(vector.group(1))]
    table = re.fullmatch(r"(?:std::collections::)?(HashMap|BTreeMap)<String,(.*)>", text)
    if table:
        return ["dict", _kind(table.group(2))]
    raise Failure(f"unsupported Rust type `{text}`: use integers, floats, bool, String, Vec, HashMap or BTreeMap")


def _owned(text):
    """The owned type the drivers use, with full paths."""
    text = re.sub(r"\s+", "", text)
    if text in SCALARS:
        return text
    vector = re.fullmatch(r"(?:std::vec::)?Vec<(.*)>", text)
    if vector:
        return f"Vec<{_owned(vector.group(1))}>"
    table = re.fullmatch(r"(?:std::collections::)?(HashMap|BTreeMap)<String,(.*)>", text)
    return f"std::collections::{table.group(1)}<String, {_owned(table.group(2))}>"


def _parameter(text):
    """(mode, owned type) for one declared parameter type."""
    text = text.strip()
    mode = ""
    reference = re.match(r"&\s*(mut\b\s*)?", text)
    if reference:
        mode = "&mut " if reference.group(1) else "&"
        text = text[reference.end():].strip()
        if text == "str":
            if mode == "&mut ":
                raise Failure("&mut str is not supported")
            return mode, "String", "str"
        slice_of = re.fullmatch(r"\[([^;]*)\]", text)
        if slice_of:
            return mode, f"Vec<{slice_of.group(1)}>", "slice"
    return mode, text, "value"


def _locate(source, name):
    code = common.blank_code(source, rust=True)
    for target in (name + SUFFIX, name):
        pattern = rf"(?m)^[ \t]*(pub(?:\([^)]*\))?[ \t]+)?fn[ \t]+({target})[ \t]*\("
        for match in re.finditer(pattern, code):
            if common.top_level(code, match.start()):
                return code, match
    raise Failure(f"no free function `{name}` at the top level (methods and generics are not supported)")


def parse(module_path, name):
    """The signature of the original and its source text."""
    source = module_path.read_text(encoding="utf-8-sig")
    code, match = _locate(source, name)
    opening = match.end() - 1
    ending = common.closing(code, opening)
    brace = code.index("{", ending)
    last = common.closing(code, brace)

    parameters, modes, types, shapes, declared = [], [], [], [], []
    for part in common.split_top(code[opening + 1:ending]):
        pattern, separator, text = part.partition(":")
        each = pattern.strip().removeprefix("mut ").strip()
        if not separator or not re.fullmatch(r"[A-Za-z_]\w*", each) or each == "self":
            raise Failure("parameters must be plain `name: Type`")
        if each in RESERVED or each.startswith(("_ta", "tigr")):
            raise Failure(f"parameter name `{each}` cannot be used")
        mode, owned, shape = _parameter(text)
        parameters.append([each, _kind(owned)])
        modes.append(mode)
        types.append(_owned(owned))
        shapes.append(shape)
        declared.append(f"{each}: {text.strip()}")

    tail = code[ending + 1:brace].strip()
    if " where " in f" {tail} ":
        raise Failure("where clauses are not supported")
    result = tail.removeprefix("->").strip() if tail else ""
    returns_text = result
    fallible = False
    wrapped = re.fullmatch(r"(?:std::result::)?Result\s*<(.*)>", result, re.S)
    if wrapped:
        pieces = common.split_top(wrapped.group(1))
        if len(pieces) != 2 or pieces[1] != "String":
            raise Failure("only Result<T, String> is supported")
        fallible, result = True, pieces[0]
    if result in ("", "()"):
        returns, owned_result = ["none"], "()"
    else:
        returns, owned_result = _kind(result), _owned(result)
    return {
        "parameters": parameters,
        "returns": returns,
        "host": {"modes": modes, "types": types, "shapes": shapes, "declared": declared,
                 "result": owned_result, "returns_text": returns_text, "fallible": fallible,
                 "visibility": (match.group(1) or "").strip(),
                 "observed": [mode == "&mut " for mode in modes]},
        "original": source[match.start():last + 1].replace(name + SUFFIX, name, 1),
    }


def _literal(value, kind):
    """Rust source for one input; the binding's declared type gives numbers their width."""
    name = kind[0]
    if name == "int":
        return "i64::MIN" if value == -(1 << 63) else str(value)
    if name == "float":
        return repr(value)
    if name == "bool":
        return "true" if value else "false"
    if name == "str":
        text = "".join(c if " " <= c <= "~" and c not in '"\\' else f"\\u{{{ord(c):x}}}" for c in value)
        return f'String::from("{text}")'
    if name == "list":
        return "vec![" + ", ".join(_literal(item, kind[1]) for item in value) + "]" if value else "Vec::new()"
    if not value:
        return "Default::default()"
    pairs = ", ".join(f"({_literal(key, ['str'])}, {_literal(item, kind[1])})" for key, item in value.items())
    return f"[{pairs}].into_iter().collect()"


def _crate(module_path):
    for folder in module_path.parents:
        if (folder / "Cargo.toml").is_file():
            return folder
    raise Failure(f"no Cargo.toml above {module_path}")


def _toolchain():
    cargo = os.environ.get("CARGO") or shutil.which("cargo")
    if not cargo:
        raise Failure("cargo is not on PATH (set CARGO to the cargo command)")
    return cargo


def observe(folder, contract, module_path, inputs, timeout):
    """Run the original on each input in a test appended to a copy of the crate."""
    host, name, unit = contract["host"], contract["function"], contract["unit"]
    source = module_path.read_text(encoding="utf-8-sig")
    code = common.blank_code(source, rust=True)
    target = name + SUFFIX if re.search(rf"fn[ \t]+{name}{SUFFIX}\b", code) else name
    test = f"tigr_record_{unit}"
    cases = []
    for values in inputs:
        lines = [f"        let mut a{i}: {host['types'][i]} = {_literal(value, contract['parameters'][i][1])};"
                 for i, value in enumerate(values)]
        arguments = []
        for i, (mode, shape) in enumerate(zip(host["modes"], host["shapes"])):
            arguments.append(f"{mode}a{i}" if mode else f"a{i}.clone()")
        # A closure borrows the arguments only for the call.
        lines += ['        println!("\\x01B");', '        eprintln!("\\x01B");',
                  "        let outcome = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| "
                  f"super::{target}({', '.join(arguments)})));",
                  '        println!("\\x01E");', '        eprintln!("\\x01E");',
                  "        let mut after = String::from(\"[\");"]
        for i in range(len(values)):
            if i:
                lines.append("        after.push(',');")
            lines.append(f"        codec::Out::put(&a{i}, &mut after);")
        lines.append("        after.push(']');")
        success = ['let mut text = String::new();']
        success.append('text.push_str("null");' if host["result"] == "()" else "codec::Out::put(&value, &mut text);")
        success.append('format!("{{\\"ok\\":{},\\"after\\":{}}}", text, after)')
        success = " ".join(success)
        value = "_" if host["result"] == "()" else "value"
        arms = []
        if host["fallible"]:
            arms.append(f"            Ok(Ok({value})) => {{ {success} }}")
            arms.append('            Ok(Err(message)) => { let mut text = String::new(); '
                        'codec::Out::put(&message, &mut text); '
                        'format!("{{\\"error\\":\\"ValueError\\",\\"message\\":{},\\"after\\":{}}}", text, after) }')
        else:
            arms.append(f"            Ok({value}) => {{ {success} }}")
        arms.append('            Err(_) => String::from("{\\"drop\\":\\"the original panics\\"}"),')
        lines += ["        let row = match outcome {", ",\n".join(arms[:-1]) + ",", arms[-1], "        };",
                  '        writeln!(results, "{}", row).unwrap();']
        cases.append("    {\n" + "\n".join(lines) + "\n    }")
    codec = (HERE / "codec.rs").read_text(encoding="utf-8")
    # Several functions keep one stack frame small.
    groups = [cases[start:start + 25] for start in range(0, len(cases), 25)]
    functions = "\n".join(
        f"    fn group{number}(results: &mut std::fs::File) {{\n        use std::io::Write;\n"
        + "\n".join(group) + "\n    }" for number, group in enumerate(groups))
    calls = "\n".join(f"        group{number}(&mut results);" for number in range(len(groups)))
    driver = (f"\n#[cfg(test)]\n#[allow(unused, clippy::all)]\nmod {test} {{\n"
              f"    mod codec {{\n{codec}\n    }}\n{functions}\n"
              f"    #[test]\n    fn {test}() {{\n"
              '        let mut results = std::fs::File::create(std::env::var("TIGR_RESULTS").unwrap()).unwrap();\n'
              f"{calls}\n    }}\n}}\n")

    crate = _crate(module_path)
    with tempfile.TemporaryDirectory(prefix="tigr-rust-") as scratch:
        scratch = Path(scratch)
        copy = scratch / "crate"
        shutil.copytree(crate, copy, ignore=shutil.ignore_patterns("target", ".git", "cargo-target"))
        edited = copy / module_path.relative_to(crate)
        edited.write_text(source + driver, encoding="utf-8", newline="\n")
        env = dict(os.environ, CARGO_TARGET_DIR=str(folder / "cargo-target"),
                   TIGR_RESULTS=str(scratch / "results"), TIGR_ANYTHING_DISABLE="1")
        build = common.run([_toolchain(), "test", "--no-run", "--message-format=json"], copy, env)
        binaries = []
        for line in build.stdout.decode("utf-8", "replace").splitlines():
            if line.startswith("{"):
                message = json.loads(line)
                if message.get("reason") == "compiler-artifact" and message.get("executable") \
                        and message["profile"]["test"]:
                    binaries.append(message["executable"])
        for binary in binaries:
            process = common.run([binary, test, "--nocapture", "--test-threads=1", "--quiet"], copy, env, timeout)
            if (scratch / "results").is_file():
                return common.observations(scratch / "results", process, len(inputs))
    raise Failure("no test binary of the crate contains this file (is the module declared?)")


def _markers(contract):
    return (f"// >>> tigr-anything {contract['unit']} (remove with `tigr-unit disable`)",
            f"// <<< tigr-anything {contract['unit']}")


def _block(contract, library_path):
    host, unit, name = contract["host"], contract["unit"], contract["function"]
    names = [each for each, _ in contract["parameters"]]
    module = f"tigr_{unit}"
    visibility = host["visibility"] + " " if host["visibility"] else ""
    returns = f" -> {host['returns_text']}" if host["returns_text"] else ""
    original = f"{name}{SUFFIX}({', '.join(names)})"
    body = []
    checks = [f"{module}::ready()"] + [f"{module}::Out::fits({'' if host['modes'][i] else '&'}{each})"
                                       for i, each in enumerate(names)]
    body.append("        let mut tigr_request = String::from(\"[\");")
    body.append(f"        if {' && '.join(checks)} {{")
    for i, each in enumerate(names):
        if i:
            body.append("            tigr_request.push(',');")
        reference = "&*" if host["modes"][i] == "&mut " else ("" if host["modes"][i] else "&")
        body.append(f"            {module}::Out::put({reference}{each}, &mut tigr_request);")
    body.append("            tigr_request.push(']');")
    body.append(f"            let tigr_reply = {module}::run(&tigr_request);")
    if any(host["observed"]):
        body.append("            let mut tigr_after = tigr_reply.after.into_iter();")
        for i, each in enumerate(names):
            take = f"<{host['types'][i]} as {module}::In>::take(tigr_after.next().unwrap())"
            if not host["observed"][i]:
                body.append("            tigr_after.next();")
            elif host["shapes"][i] == "slice":
                body.append(f"            {each}.clone_from_slice(&{take});")
            else:
                body.append(f"            *{each} = {take};")
    value = f"<{host['result']} as {module}::In>::take(tigr_reply.ok)"
    body.append("            return match tigr_reply.error {")
    body.append(f"                None => {'Ok(' + value + ')' if host['fallible'] else value},")
    if host["fallible"]:
        body.append('                Some((kind, message)) if kind == "ValueError" => Err(message),')
    body.append('                Some((kind, message)) => panic!("{kind}: {message}"),')
    body.append("            };")
    body.append("        }")

    shim = (HERE / "shim.rs").read_text(encoding="utf-8")
    codec = (HERE / "codec.rs").read_text(encoding="utf-8")
    constants = (f"const LIBRARY: &[u8] = include_bytes!({json.dumps(library_path)});\n"
                 f"const HASH: &str = \"{contract['library_hash']}\";\n"
                 f"const FILE: &str = \"{unit}.dll\";\n"
                 f"const CONTRACT: &str = {json.dumps(contract['signature'])};\n")
    begin, end = _markers(contract)
    gate = '#[cfg(all(windows, target_pointer_width = "64"))]'
    return "\n".join([
        begin,
        "#[allow(unused_mut, unreachable_code, clippy::all)]",
        f"{visibility}fn {name}({', '.join(host['declared'])}){returns} {{",
        f"    {gate}",
        "    {", *body, "    }",
        f"    {original}",
        "}",
        "",
        gate,
        "#[allow(dead_code, clippy::all)]",
        f"mod {module} {{",
        constants, codec, shim,
        "}",
        end,
    ]) + "\n"


def enable(folder, contract, module_path, library):
    """Rename the original and append a function of the same name that calls the embedded library."""
    name = contract["function"]
    begin, _ = _markers(contract)
    data = module_path.read_bytes()
    if begin.encode() in data:
        return False
    _, match = _locate(data.decode("utf-8-sig"), name)
    changed, count = re.subn(rb"(?m)^([ \t]*(?:pub(?:\([^)]*\))?[ \t]+)?fn[ \t]+)" + name.encode() + rb"(?=[ \t]*\()",
                             rb"\g<1>" + (name + SUFFIX).encode(), data, count=1)
    if count != 1 or match.group(2) != name:
        raise Failure(f"cannot find the declaration of {name}")
    newline = "\r\n" if b"\r\n" in data else "\n"
    block = _block(contract, os.path.relpath(library, module_path.parent).replace("\\", "/"))
    separator = "" if data.endswith(b"\n") else newline
    module_path.write_bytes(changed + (separator + block.replace("\n", newline)).encode("utf-8"))
    (folder / "enabled.json").write_text(json.dumps({"added": len(separator)}) + "\n", encoding="utf-8")
    return True


def disable(folder, contract, module_path):
    """Remove the appended block and give the original its name back."""
    name = contract["function"]
    begin, end = _markers(contract)
    data = module_path.read_bytes()
    start = data.find(begin.encode())
    if start < 0:
        return False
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
    data = data[:start] + data[stop:]
    module_path.write_bytes(re.sub(rb"(?m)^([ \t]*(?:pub(?:\([^)]*\))?[ \t]+)?fn[ \t]+)" + (name + SUFFIX).encode()
                                   + rb"(?=[ \t]*\()", rb"\g<1>" + name.encode(), data, count=1))
    return True
