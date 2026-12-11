"""Call a ported Tigr function from Python. Copied into each unit folder.

A call goes to the original function when the library is missing, when
TIGR_ANYTHING_DISABLE is set, or when an argument is outside the declared types.
A library built by DaoMai 0.2.4 or later raises runtime faults as exceptions; with an
earlier compiler they end the process. Enable a unit only after `gate` passes.
"""

import ctypes
import functools
import inspect
import json
import math
import os
import sys
import warnings
from pathlib import Path

ERRORS = {
    kind.__name__: kind
    for kind in (
        ValueError, TypeError, KeyError, IndexError, OverflowError,
        ZeroDivisionError, NotImplementedError, RuntimeError, Exception,
    )
}
MAX_REQUEST = 1 << 20
# Narrower numbers of Go and Rust originals: kind ["int", "u8"]. Unsigned 64-bit values above int are out of range.
RANGES = {
    "i8": (-128, 127), "i16": (-32768, 32767), "i32": (-(1 << 31), (1 << 31) - 1),
    "u8": (0, 255), "u16": (0, 65535), "u32": (0, (1 << 32) - 1), "u64": (0, (1 << 63) - 1),
}


class BridgeError(RuntimeError):
    """The library could not be loaded or answered outside its contract."""


def library_name(unit_name):
    """Return the file name DaoMai gives the unit's shared library here."""
    if sys.platform == "win32":
        return f"{unit_name}.windows-x64.dll"
    return f"{unit_name}.linux-x64.so"


def in_domain(value, kind, seen):
    """Whether value has exactly the declared type and survives the boundary."""
    name = kind[0]
    if name == "int":
        low, high = RANGES[kind[1]] if len(kind) > 1 else (-(1 << 63), (1 << 63) - 1)
        return type(value) is int and low <= value <= high
    if name == "float":
        return type(value) is float and math.isfinite(value)
    if name == "bool":
        return type(value) is bool
    if name == "str":
        return type(value) is str and not any("\ud800" <= c <= "\udfff" for c in value)
    if name == "none":
        return value is None
    # Containers: the same object twice would lose its aliasing in the copy.
    if id(value) in seen:
        return False
    seen.add(id(value))
    if name == "list":
        return type(value) is list and all(in_domain(item, kind[1], seen) for item in value)
    return type(value) is dict and all(
        in_domain(key, ["str"], seen) and in_domain(item, kind[1], seen)
        for key, item in value.items()
    )


def write_back(target, source):
    """Apply the port's mutations to the caller's list or dict, keeping identity."""
    def merged(old, new):
        if type(old) is type(new) and type(old) in (list, dict):
            write_back(old, new)
            return old
        return new

    if type(target) is list:
        values = [merged(target[i], item) if i < len(target) else item for i, item in enumerate(source)]
        target[:] = values
        return
    values = {key: merged(target.get(key), item) for key, item in source.items()}
    target.clear()
    target.update(values)


class Unit:
    """One built unit: its contract and its shared library."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.contract = json.loads((self.folder / "unit.json").read_text(encoding="utf-8"))
        self.library_path = self.folder / library_name(self.contract["unit"])
        self._library = None

    def load(self):
        """Load the library and check that it was built for this contract."""
        if self._library is not None:
            return self._library
        if ctypes.sizeof(ctypes.c_void_p) != 8:
            raise BridgeError("the bridge requires 64-bit Python")
        try:
            library = ctypes.PyDLL(str(self.library_path.resolve()))
            for symbol, arguments in (
                ("ta_contract", (ctypes.c_void_p, ctypes.c_int64)),
                ("ta_call", (ctypes.c_char_p, ctypes.c_int64)),
                ("ta_read", (ctypes.c_void_p, ctypes.c_int64)),
            ):
                function = getattr(library, symbol)
                function.argtypes = arguments
                function.restype = ctypes.c_int64
        except (AttributeError, OSError) as error:
            raise BridgeError(f"cannot load {self.library_path}: {error}") from error
        buffer = ctypes.create_string_buffer(65536)
        size = library.ta_contract(buffer, len(buffer))
        if size < 0 or buffer.raw[:size].decode("ascii") != self.contract["signature"]:
            raise BridgeError("the library was built for a different signature; run `refresh`")
        self._library = library
        return library

    def invoke(self, arguments):
        """Run the port on in-domain arguments; mutate them as the port did."""
        library = self.load()
        request = json.dumps(arguments, ensure_ascii=True, allow_nan=False).encode("ascii")
        if len(request) > MAX_REQUEST:
            raise BridgeError("arguments are larger than the bridge accepts")
        # The port prints straight to the process descriptors.
        sys.stdout.flush()
        size = library.ta_call(request, len(request))
        if size < 0:
            raise BridgeError("the library rejected the request")
        buffer = ctypes.create_string_buffer(size + 1)
        if library.ta_read(buffer, size) != size:
            raise BridgeError("the library reply was truncated")
        reply = json.loads(buffer.raw[:size].decode("ascii"))
        for value, after in zip(arguments, reply["after"]):
            if type(value) in (list, dict):
                write_back(value, after)
        if "error" in reply:
            kind = ERRORS.get(reply["error"], BridgeError)
            raise kind(reply["message"]) if reply["message"] else kind()
        return reply["ok"]

    def wrap(self, original):
        """Return original's replacement, with the same signature."""
        names = [name for name, _ in self.contract["parameters"]]
        kinds = [kind for _, kind in self.contract["parameters"]]
        signature = inspect.signature(original)
        if list(signature.parameters) != names:
            raise BridgeError("the original's parameters changed; run `bridge` again")
        if os.environ.get("TIGR_ANYTHING_DISABLE"):
            return original
        try:
            self.load()
        except BridgeError as error:
            warnings.warn(f"tigr-anything: using the Python original ({error})", RuntimeWarning)
            return original

        @functools.wraps(original)
        def ported(*args, **kwargs):
            try:
                bound = signature.bind(*args, **kwargs)
            except TypeError:
                return original(*args, **kwargs)
            bound.apply_defaults()
            values = [bound.arguments[name] for name in names]
            seen = set()
            if not all(in_domain(value, kind, seen) for value, kind in zip(values, kinds)):
                return original(*args, **kwargs)
            return self.invoke(values)

        return ported
