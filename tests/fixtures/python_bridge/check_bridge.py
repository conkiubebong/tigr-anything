"""Compare original Python calls with generated, in-process Tigr calls."""

from concurrent.futures import ThreadPoolExecutor
import ctypes
from functools import wraps
from importlib.util import module_from_spec, spec_from_file_location
from inspect import signature
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calculations as source


def load_wrapper(path):
    spec = spec_from_file_location("generated_bridge", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def outcome(function, args, kwargs):
    try:
        value = function(*args, **kwargs)
        return "result", type(value), value
    except Exception as error:
        return "error", type(error), error.args


def spy(original, original_calls):
    @wraps(original)
    def counted(*args, **kwargs):
        original_calls.append(original.__name__)
        return original(*args, **kwargs)

    counted.__signature__ = signature(original)
    return counted


def test(root, oracle_path):
    module = load_wrapper(root / "verified" / "python_bridge.py")
    library_name = "python_i64_bridge.windows-x64.dll" if sys.platform == "win32" else "python_i64_bridge.linux-x64.so"
    bridge = module.Bridge(root / "verified" / library_name)
    counts = []
    scaled = bridge.bind(spy(source.scaled, counts))
    divide = bridge.bind(spy(source.checked_divide, counts))
    identity = bridge.bind(spy(source.identity, counts))
    combine = bridge.bind(spy(source.combine, counts))
    zero = bridge.bind(spy(source.zero, counts))
    assert signature(scaled) == signature(source.scaled)
    assert scaled.__name__ == source.scaled.__name__
    assert not bridge.enabled and scaled(7) == source.scaled(7) and counts == ["scaled"]
    bridge.enable()
    bridge.enable()
    counts.clear()
    bindings = {wrapper.__name__: wrapper for wrapper in (scaled, divide, identity, combine, zero)}
    cases = [
        json.loads(line)
        for line in Path(__file__).with_name("cases.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    oracle = []
    if oracle_path:
        oracle = [json.loads(line) for line in Path(oracle_path).read_text(encoding="utf-8").splitlines()]
        assert len(oracle) == len(cases)
    for index, case in enumerate(cases):
        name, args = case["fn"], case["args"]
        kwargs = case.get("kwargs", {})
        actual = outcome(bindings[name], args, kwargs)
        assert actual == outcome(getattr(source, name), args, kwargs), case
        if oracle:
            recorded = oracle[index]
            assert (recorded["fn"], recorded["args"], recorded.get("kwargs", {})) == (name, args, kwargs)
            kind, value_type, payload = actual
            if kind == "error":
                assert recorded["error"] == value_type.__name__ + ": " + payload[0], case
            else:
                value = recorded["ok"]
                if type(value) is dict and set(value) == {"$int"}:
                    value = int(value["$int"])
                assert type(value) is value_type and value == payload, case
    assert counts == [], counts
    print(f"PASS {len(cases)} native values and exception outcomes, positional-only/default/keyword-only signature")
    if oracle:
        print("PASS all native outcomes match the Rust Anything recording")
    assert identity(1 << 100) == 1 << 100
    assert type(identity(True)) is bool
    assert outcome(scaled, (), {"value": 1}) == outcome(source.scaled, (), {"value": 1})
    assert counts == ["identity", "identity", "scaled"]
    bridge.disable()
    assert not bridge.enabled and divide(8, 2) == 4 and counts[-1] == "checked_divide"
    bridge.enable()
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(scaled, range(64))) == [source.scaled(i) for i in range(64)]
    print("PASS explicit switch, exact out-of-domain fallback, and concurrent Python callers")

    stub = module.Bridge(root / "stub" / library_name)
    placeholder = stub.bind(source.scaled)
    stub.enable()
    assert outcome(placeholder, (1,), {}) == (
        "error", NotImplementedError, ("port implementation required: scaled",)
    )
    wrong = module.Bridge(root / "wrong" / library_name)
    try:
        wrong.enable()
    except module.BridgeError as error:
        assert "contract" in str(error) and not wrong.enabled
    else:
        raise AssertionError("a mismatched library was enabled")
    print("PASS fail-closed stub and incompatible native contract")

    native = ctypes.PyDLL(str(root / "verified" / library_name)).tigr_i64_call_1
    native.argtypes = (ctypes.c_int64, ctypes.c_int64, ctypes.c_void_p, ctypes.c_int64)
    native.restype = ctypes.c_int64
    frame = (ctypes.c_int64 * 3)()
    ctypes.memset(frame, 0x5A, ctypes.sizeof(frame))
    assert native(5, 0, frame, 1) == 255
    assert bytes(frame)[:16] == b"Z" * 16
    assert bytes(frame)[17:] == b"Z" * 7
    print("PASS undersized exception frame stays within its byte capacity")


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else None)
