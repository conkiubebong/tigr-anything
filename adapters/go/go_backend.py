"""Go side of the one-function porting loop: read the signature, run the original, wire the port.

Supported: top-level functions over int, int64, float64, bool, string, []T and map[string]T,
returning T, error, (T, error) or nothing. A returned error is observed as ValueError with
the same text. The enabled port runs on windows/amd64; other builds keep the Go original.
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
SCALARS = {"int": ["int"], "int64": ["int"], "float64": ["float"], "float32": ["float", "f32"], "bool": ["bool"],
           "string": ["str"], "byte": ["int", "u8"], "uint8": ["int", "u8"], "uint16": ["int", "u16"],
           "uint32": ["int", "u32"], "uint": ["int", "u64"], "uint64": ["int", "u64"], "int8": ["int", "i8"],
           "int16": ["int", "i16"], "int32": ["int", "i32"], "rune": ["int", "i32"]}
RESERVED = {"const", "enum", "extern", "match", "case", "struct", "mem", "callback", "def", "class", "from", "in"}
SUFFIX = "TigrOriginal"


def _kind(text):
    text = text.strip()
    if text in SCALARS:
        return list(SCALARS[text])
    if text.startswith("[]"):
        return ["list", _kind(text[2:])]
    if text.startswith("map[string]"):
        return ["dict", _kind(text[len("map[string]"):])]
    raise Failure(f"unsupported Go type `{text}`: use integers, floats, bool, string, []T or map[string]T")


def _locate(source, name):
    code = common.blank_code(source, rust=False)
    for match in re.finditer(rf"^func[ \t]+({name}(?:{SUFFIX})?)[ \t]*\(", code, re.M):
        if match.group(1) == name + SUFFIX or not re.search(rf"^func[ \t]+{name}{SUFFIX}\b", code, re.M):
            return code, match
    raise Failure(f"no top-level function `{name}` (methods and generic functions are not supported)")


def parse(module_path, name):
    """The signature of the original and its source text."""
    source = module_path.read_text(encoding="utf-8-sig")
    code, match = _locate(source, name)
    opening = match.end() - 1
    ending = common.closing(code, opening)
    brace = ending + 1
    while code[brace] != "{":
        if code[brace] in "([":
            brace = common.closing(code, brace)
        brace += 1
    last = common.closing(code, brace)

    declared, waiting = [], []
    for part in common.split_top(code[opening + 1:ending]):
        pieces = part.split(None, 1)
        waiting.append(pieces[0])
        if len(pieces) == 2:
            declared += [(each, pieces[1]) for each in waiting]
            waiting = []
    if waiting:
        raise Failure("every Go parameter needs a name and a type")
    parameters = []
    for each, text in declared:
        if each == "_" or each in RESERVED or not each.isascii() or each.startswith(("_ta", "tigr")):
            raise Failure(f"parameter name `{each}` cannot be used")
        parameters.append([each, _kind(text)])

    results = code[ending + 1:brace].strip()
    if results.startswith("("):
        results = common.split_top(results[1:-1])
        if len(results) > 1 and any(" " in item for item in results):
            raise Failure("named results are not supported")
    else:
        results = [results] if results else []
    fallible = bool(results) and results[-1] == "error"
    values = results[:-1] if fallible else results
    if len(values) > 1:
        raise Failure("only one result value (plus an optional error) is supported")
    package = re.search(r"^package[ \t]+(\w+)", code, re.M)
    return {
        "parameters": parameters,
        "returns": _kind(values[0]) if values else ["none"],
        "host": {"package": package.group(1), "types": [text for _, text in declared],
                 "result": values[0] if values else "", "fallible": fallible,
                 "observed": [kind[0] in ("list", "dict") for _, kind in parameters]},
        "original": source[match.start():last + 1].replace(name + SUFFIX, name, 1),
    }


def _toolchain():
    go = os.environ.get("GO") or shutil.which("go")
    if not go:
        raise Failure("Go is not on PATH (set GO to the go command)")
    return go


def _template(file, prefix, **values):
    text = (HERE / file).read_text(encoding="utf-8").replace("@P@", prefix)
    for key, value in values.items():
        text = text.replace(f"@{key}@", value)
    return text


def observe(folder, contract, module_path, inputs, timeout):
    """Run the original on each input through a test file that only the build sees."""
    host, name = contract["host"], contract["function"]
    prefix = "tigrRecord"
    package = module_path.parent
    lines = []
    for index, text in enumerate(host["types"]):
        lines += [f"\t\tvar a{index} {text}",
                  f"\t\tif err := json.Unmarshal(c[{index}], &a{index}); err != nil {{", "\t\t\tt.Fatal(err)", "\t\t}"]
    arguments = ", ".join(f"a{i}" for i in range(len(host["types"])))
    target = name + (SUFFIX if re.search(rf"^func[ \t]+{name}{SUFFIX}\b",
                                         module_path.read_text(encoding="utf-8-sig"), re.M) else "")
    call = f"{target}({arguments})"
    wanted = (["value"] if host["result"] else []) + (["failure"] if host["fallible"] else [])
    assign = f"{', '.join(wanted)} := {call}" if wanted else call
    after = f"{prefix}JSON({arguments})"
    success = ('`{"ok":` + ' + (f"{prefix}One(value)" if host["result"] else '"null"')
               + f' + `,"after":` + {after} + "}}"')
    report = []
    if host["fallible"]:
        report += ["\t\t\tif failure != nil {",
                   f'\t\t\t\trow = `{{"error":"ValueError","message":` + {prefix}One(failure.Error()) + `,"after":` + {after} + "}}"',
                   "\t\t\t} else {", f"\t\t\t\trow = {success}", "\t\t\t}"]
    else:
        report.append(f"\t\t\trow = {success}")
    driver = "\n".join([
        f"package {host['package']}", "",
        "import (", '\t"encoding/json"', '\t"fmt"', '\t"math"', '\t"os"', '\t"reflect"', '\t"sort"',
        '\t"strconv"', '\t"strings"', '\t"testing"', '\t"unicode/utf16"', ")", "",
        _template("codec.go", prefix),
        f"func {prefix}One(value any) string {{",
        f"\ttext := {prefix}JSON(value)", "\treturn text[1 : len(text)-1]", "}", "",
        "func TestTigrRecordUnit(t *testing.T) {",
        '\tdata, err := os.ReadFile(os.Getenv("TIGR_INPUTS"))', "\tif err != nil {", "\t\tt.Fatal(err)", "\t}",
        "\tvar cases [][]json.RawMessage",
        "\tif err := json.Unmarshal(data, &cases); err != nil {", "\t\tt.Fatal(err)", "\t}",
        '\tresults, err := os.Create(os.Getenv("TIGR_RESULTS"))', "\tif err != nil {", "\t\tt.Fatal(err)", "\t}",
        "\tdefer results.Close()",
        "\tfor _, c := range cases {",
        *lines,
        '\t\trow := ""',
        '\t\tfmt.Fprint(os.Stdout, "\\x01B\\n")', '\t\tfmt.Fprint(os.Stderr, "\\x01B\\n")',
        "\t\tfunc() {",
        "\t\t\tdefer func() {", "\t\t\t\tif problem := recover(); problem != nil {",
        '\t\t\t\t\trow = `{"drop":"the original panics"}`', "\t\t\t\t}", "\t\t\t}()",
        f"\t\t\t{assign}",
        *report,
        "\t\t}()",
        '\t\tfmt.Fprint(os.Stdout, "\\x01E\\n")', '\t\tfmt.Fprint(os.Stderr, "\\x01E\\n")',
        '\t\tfmt.Fprintln(results, row)',
        "\t}",
        "}", "",
    ])
    with tempfile.TemporaryDirectory(prefix="tigr-go-") as scratch:
        scratch = Path(scratch)
        (scratch / "driver.go").write_text(driver, encoding="utf-8", newline="\n")
        (scratch / "overlay.json").write_text(json.dumps(
            {"Replace": {str(package / "zz_tigr_record_test.go"): str(scratch / "driver.go")}}), encoding="utf-8")
        (scratch / "inputs.json").write_text(json.dumps(inputs), encoding="utf-8")
        binary = scratch / "record.test.exe"
        common.run([_toolchain(), "test", "-c", f"-overlay={scratch / 'overlay.json'}", "-o", str(binary), "."], package)
        env = dict(os.environ, TIGR_INPUTS=str(scratch / "inputs.json"), TIGR_RESULTS=str(scratch / "results"),
                   TIGR_ANYTHING_DISABLE="1")
        process = common.run([str(binary), "-test.run=^TestTigrRecordUnit$"], package, env, timeout)
        return common.observations(scratch / "results", process, len(inputs))


def _shim(folder, contract, module_path, embed):
    host, unit, name = contract["host"], contract["unit"], contract["function"]
    prefix = "tigr" + "".join(part.capitalize() for part in unit.split("_"))
    names = [each for each, _ in contract["parameters"]]
    signature = ", ".join(f"{each} {text}" for each, text in zip(names, host["types"]))
    results = ([host["result"]] if host["result"] else []) + (["error"] if host["fallible"] else [])
    named = ", ".join(f"tigrResult{i} {text}" for i, text in enumerate(results))
    declared = f" ({named})" if results else ""
    original = f"{name}{SUFFIX}({', '.join(names)})"
    fallback = f"return {original}" if results else f"{original}\n\t\treturn"
    checks = " || ".join(["!" + prefix + "Ready()"]
                         + [f"!{prefix}Fits(reflect.ValueOf({each}))" for each in names])
    body = [f"func {name}({signature}){declared} {{", f"\tif {checks} {{", f"\t\t{fallback}", "\t}",
            f"\ttigrReply := {prefix}Run({prefix}JSON({', '.join(names)}))"]
    if any(host["observed"]):
        body.append('\ttigrAfter := tigrReply["after"].([]any)')
        body += [f"\t{prefix}Set(reflect.ValueOf({each}), tigrAfter[{i}])"
                 for i, each in enumerate(names) if host["observed"][i]]
    body.append('\tif tigrKind, failed := tigrReply["error"]; failed {')
    if host["fallible"]:
        body += ['\t\tif tigrKind == "ValueError" {',
                 f'\t\t\ttigrResult{len(results) - 1} = errors.New(tigrReply["message"].(string))',
                 "\t\t\treturn", "\t\t}"]
    body += ['\t\tpanic(fmt.Sprint(tigrKind, ": ", tigrReply["message"]))', "\t}"]
    if host["result"]:
        body.append(f'\t{prefix}Set(reflect.ValueOf(&tigrResult0).Elem(), tigrReply["ok"])')
    body += ["\treturn", "}"]
    imports = ["bytes", "_", "errors", "fmt", "math", "os", "path/filepath", "reflect", "sort", "strconv",
               "strings", "sync", "syscall", "unicode/utf16", "unicode/utf8", "unsafe"]
    block = ['\t_ "embed"' if item == "_" else f'\t"{item}"' for item in imports]
    return "\n".join([
        "// Code generated by tigr-anything. DO NOT EDIT. Remove it with `tigr-unit disable`.", "",
        f"package {host['package']}", "", "import (", *block, ")", "",
        f"//go:embed {embed}", f"var {prefix}Library []byte", "",
        *body, "",
        _template("codec.go", prefix),
        _template("shim.go", prefix, UNIT=unit, HASH=contract["library_hash"],
                  CONTRACT=json.dumps(contract["signature"])),
    ])


def _files(contract, module_path):
    unit = contract["unit"]
    return (module_path.parent / f"tigr_{unit}_windows_amd64.go", module_path.parent / f"tigr_{unit}_other.go")


def enable(folder, contract, module_path, library):
    """Rename the original and add a function of the same name that calls the embedded library."""
    name, host = contract["function"], contract["host"]
    windows, other = _files(contract, module_path)
    if windows.exists():
        return False
    try:
        embed = library.relative_to(module_path.parent).as_posix()
    except ValueError:
        raise Failure("keep the unit folder inside the Go package folder") from None
    data = module_path.read_bytes()
    changed, count = re.subn(rb"(?m)^(func[ \t]+)" + name.encode() + rb"(?=[ \t]*\()",
                             rb"\g<1>" + (name + SUFFIX).encode(), data)
    if count != 1:
        raise Failure(f"cannot find the declaration of {name}")
    names = [each for each, _ in contract["parameters"]]
    signature = ", ".join(f"{each} {text}" for each, text in zip(names, host["types"]))
    results = ([host["result"]] if host["result"] else []) + (["error"] if host["fallible"] else [])
    declared = f" ({', '.join(results)})" if results else ""
    forward = f"{'return ' if results else ''}{name}{SUFFIX}({', '.join(names)})"
    windows.write_text(_shim(folder, contract, module_path, embed), encoding="utf-8", newline="\n")
    other.write_text("// Code generated by tigr-anything. DO NOT EDIT.\n\n//go:build !(windows && amd64)\n\n"
                     f"package {host['package']}\n\nfunc {name}({signature}){declared} {{\n\t{forward}\n}}\n",
                     encoding="utf-8", newline="\n")
    module_path.write_bytes(changed)
    return True


def disable(folder, contract, module_path):
    """Give the original its name back and delete the generated files."""
    name = contract["function"]
    data = module_path.read_bytes()
    restored = re.sub(rb"(?m)^(func[ \t]+)" + (name + SUFFIX).encode() + rb"(?=[ \t]*\()",
                      rb"\g<1>" + name.encode(), data)
    found = restored != data or any(path.exists() for path in _files(contract, module_path))
    module_path.write_bytes(restored)
    for path in _files(contract, module_path):
        path.unlink(missing_ok=True)
    return found
