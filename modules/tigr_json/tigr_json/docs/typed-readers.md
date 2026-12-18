# Typed readers (`tigr_json_value`)

The `sj_dec_*` functions mirror the rules of a serde `derive(Deserialize)` struct. They share an `SjDec`: read every field, then check `d.ok` once.

```tigr
from tigr_json_value import *

def main() -> None:
    r: SjResult = sj_parse('{"name":"cam","port":8080,"mode":"fast"}')
    if not r.ok or r.val.kind != SJ_OBJ:
        return
    o: SjVal = r.val
    d: SjDec = SjDec()
    name: str = sj_dec_str(d, o, "name", True, "")
    port: int = sj_dec_u16(d, o, "port", False, 80)
    secure: bool = sj_dec_bool(d, o, "secure", False, False)
    mode: str = sj_dec_enum(d, o, "mode", "slow", ["slow", "fast"], "")
    sj_dec_only(d, o, ["name", "port", "secure", "mode"])
    sj_dec_no_dups(d, o, ["name", "port", "secure", "mode"])
    if d.ok:
        print(name, port, secure, mode)    # cam 8080 False fast

main()
```

Check that the value is an object (`kind == SJ_OBJ`) before reading fields. The readers treat any other value as an object with no members, so optional fields would silently take their defaults.

## Rules

- A missing field gives `default`; with `required=True` it also sets `d.ok` to `False`.
- A present field of the wrong type, `null` included, sets `d.ok` to `False` and gives `default`.
- `d.ok` stays `False` once set.

## Readers

| Function | Field type |
|---|---|
| `sj_dec_str(d, obj, key, required, default)` | `String` |
| `sj_dec_bool(d, obj, key, required, default)` | `bool` |
| `sj_dec_u8`, `sj_dec_u16`, `sj_dec_u32` (same arguments) | `u8`, `u16`, `u32`; negative, fractional and too large values fail |
| `sj_dec_u64`, `sj_dec_usize` (same arguments) | unsigned, up to `2^63-1`; larger values are not supported (see [known issue](troubleshooting.md#known-issue-unsigned-readers-can-trap)) |
| `sj_dec_uint(d, obj, key, required, default, max_value)` | unsigned with your own maximum |
| `sj_dec_float(d, obj, key, required, default)` | `f64`; integers are accepted |
| `sj_dec_f32(d, obj, key, required, default)` | `f32`; the result, default included, is rounded to binary32 |
| `sj_dec_strlist(d, obj, key, required)` | `Vec<String>`; missing gives an empty list |
| `sj_dec_member(d, obj, key, required, kind)` | a nested value of `kind`, such as `SJ_OBJ` or `SJ_ARR`; missing or wrong gives a JSON null |
| `sj_dec_enum(d, obj, key, default, allowed, other)` | a unit-variant enum written as a string; missing gives `default` |

In `sj_dec_enum`, a string outside `allowed` fails when `other` is `""`. Otherwise it returns `other`, like a `#[serde(other)]` variant.

## Whole-object checks

| Function | Fails when |
|---|---|
| `sj_dec_only(d, obj, allowed)` | the object has a key outside `allowed` (`deny_unknown_fields`) |
| `sj_dec_no_dups(d, obj, known)` | a key in `known` appeared twice in the input |

`sj_is_null(obj, key)` tells a present `null` (an `Option` field that is `None`) from other values. Use it before a typed reader, because the readers reject `null`.

Reading a struct from a JSON array (serde's positional form) is not supported.
