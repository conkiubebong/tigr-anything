# Bounded decoding (`tigr_json`)

`parse_object` and `parse_array` validate one complete document and split its top level into raw tokens. Nothing below the top level is decoded until you ask for it.

```tigr
from tigr_json import JsonArray, JsonObject, parse_array, parse_object

def main() -> None:
    doc: JsonObject = parse_object('{"enabled":true,"name":"view","note":null,"nested":{"x":1}}')
    assert doc.error_code == 0
    assert doc.boolean("enabled", False)
    assert doc.text("name", "") == "view"
    assert doc.has("note") and doc.raw("note", "") == "null"
    print(doc.raw("nested", ""))     # {"x":1}

    items: JsonArray = parse_array('[1,{"ready":true}]')
    assert items.error_code == 0 and items.size() == 2
    print(items.raw(1, ""))          # {"ready":true}

main()
```

## Functions

| Function | Result |
|---|---|
| `parse_object(source: str, max_bytes: int = 1048576, max_depth: int = 32)` | `JsonObject` |
| `parse_array(source: str, max_bytes: int = 1048576, max_depth: int = 32)` | `JsonArray` |

Always check `error_code` first; `0` means success. See the [error codes](troubleshooting.md#error-codes-of-tigr_json).

## `JsonObject`

Fields: `values: dict[str, str]` (decoded key to raw token) and `error_code: int`. After a failed parse `values` may hold the members read before the error, so use the methods, which return the fallback in that case.

| Method | Returns |
|---|---|
| `has(key)` | `True` when the parse succeeded and the member exists. A `null` member exists. |
| `raw(key, fallback)` | The original token (strings keep their quotes), or `fallback`. |
| `text(key, fallback)` | The decoded string, or `fallback` when the member is missing or is not a string. |
| `integer(key, fallback)` | A signed 64-bit integer. Missing, fractional, exponent, out-of-range and non-number tokens give `fallback`. |
| `boolean(key, fallback)` | `True` or `False` for `true` or `false`, otherwise `fallback`. |

## `JsonArray`

Fields: `values: list[str]` (element tokens in input order) and `error_code: int`.

| Method | Returns |
|---|---|
| `size()` | Number of elements, `0` after a failed parse. |
| `raw(index, fallback)` | The zero-based element token, or `fallback` on a failed parse or an index out of range. |

## What is accepted

- The top level must be an object for `parse_object` and an array for `parse_array`. Only JSON white space may surround it.
- Strings with raw control characters, unknown escapes or unpaired UTF-16 surrogates are rejected. A surrogate pair decodes to one character.
- Numbers follow the JSON grammar and are not converted to floating point.
- `parse_object` rejects a repeated key at the top level, compared after unescaping. Keys inside nested values are not checked: parse the nested token again if you need that rule there.
- `max_bytes` limits the UTF-8 size of the input.
- `max_depth` limits nesting below the top-level container: with `max_depth=1` a member may be a scalar or an empty container, but not a non-empty one. A value below `1` rejects every input.

See [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259.html) for the JSON grammar.
