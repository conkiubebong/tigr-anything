# Value tree (`tigr_json_value`)

A work-alike of `serde_json::Value`: a tree, a parser, and writers that print what serde_json 1.0 prints.

```tigr
from tigr_json_value import *

def main() -> None:
    r: SjResult = sj_parse('{"x":1,"tags":["a","b"]}')
    if not r.ok:
        return
    x: SjVal = sj_get(r.val, "x")
    print(x.kind == SJ_INT, x.num)         # True 1
    tags: SjVal = sj_get(r.val, "tags")
    for tag in tags.items:
        print(tag.s)                       # a, then b

    out: SjVal = sj_map()
    sj_set(out, "greeting", sj_str("hello"))
    sj_set(out, "count", sj_int(42))
    print(sj_dumps(out))                   # {"count":42,"greeting":"hello"}
    print(sj_dumps_pretty(out))

main()
```

## Parse

| Function | Behaviour |
|---|---|
| `sj_parse(text) -> SjResult` | One value with optional white space around it, like `serde_json::from_str`. |
| `sj_parse_bytes(data: list[u8]) -> SjResult` | The same from bytes. Invalid UTF-8 and NUL bytes are errors. |

`SjResult` has `ok: bool` and `val: SjVal`. Check `ok` first; `val` is a JSON null when parsing failed. No error position or message is reported.

- Nesting deeper than 127 levels (`SJ_MAX_DEPTH`) is rejected.
- A repeated key keeps the last value. The repeated names are recorded in `dups`.
- An integer token within `-2^63 .. 2^64-1` becomes `SJ_INT`. Other numbers, and `-0`, become `SJ_FLOAT`. A number that overflows f64, such as `1e999`, is an error.

## `SjVal`

| Field | Holds |
|---|---|
| `kind` | `SJ_NULL`, `SJ_BOOL`, `SJ_INT`, `SJ_FLOAT`, `SJ_STR`, `SJ_ARR`, `SJ_OBJ`, or `SJ_F32` (only from `sj_f32`) |
| `b` | the boolean |
| `num` | the number as text |
| `s` | the decoded string |
| `items` | array elements, or object member values |
| `keys` | object member names, matching `items` by index |
| `ordered` | `True` for a struct object, which prints in insertion order |
| `dups` | keys that appeared more than once in the parsed object |

A parsed object stores its keys sorted. An object you build stores them in insertion order, and `sj_map()` objects are sorted when printed.

## Build

| Function | Creates or does |
|---|---|
| `sj_null()`, `sj_bool(b)`, `sj_int(i)`, `sj_str(s)` | a scalar |
| `sj_f64(x)` | a number from an f64; NaN and infinities become null |
| `sj_f32(x)` | a number printed as serde_json prints an `f32`; NaN, infinities and values outside the f32 range become null |
| `sj_arr()`, `sj_push(arr, v)` | an array, and append to it |
| `sj_map()` | an object whose keys print sorted (serde_json `Map`) |
| `sj_struct()` | an object whose keys print in insertion order (`derive(Serialize)` struct) |
| `sj_set(obj, key, v)` | add a member, or replace the value of an existing key |

## Read

| Function | Returns |
|---|---|
| `sj_get(obj, key)` | the member, or a JSON null when absent |
| `sj_has(obj, key)` | `True` when `obj` is an object with that member |
| `sj_find(obj, key)` | the member index, or `-1` |
| `sj_is_null(obj, key)` | `True` when the member is present and is `null` |

For typed fields see [Typed readers](typed-readers.md).

## Write

| Function | Output |
|---|---|
| `sj_dumps(v)` | compact, like `serde_json::to_string` |
| `sj_dumps_pretty(v)` | two-space indent, like `serde_json::to_string_pretty` |
| `sj_size(v)` | UTF-8 byte length of the compact form |

Strings escape `"`, `\` and control characters; other characters, including non-ASCII, are written as they are. Integers print as written. Other numbers print as the shortest text that reads back to the same value.

```tigr
from tigr_json_value import *

def main() -> None:
    s: SjVal = sj_struct()
    sj_set(s, "z", sj_f32(1.7))
    sj_set(s, "a", sj_f64(100.0))
    print(sj_dumps(s))     # {"z":1.7,"a":100.0}
    print(sj_size(s))      # 19

main()
```

## Lower-level names

These are public but are the building blocks of the functions above.

| Name | Role |
|---|---|
| `SjParser` | the parser state used by `sj_parse` |
| `sj_int_fits(tok)` | whether an integer token stays an integer |
| `sj_utf8_valid(data)` | UTF-8 check used by `sj_parse_bytes` |
| `sj_sort_keys(obj)`, `sj_order(v)` | sort an object's members; member indexes in print order |
| `sj_write(v, parts)`, `sj_write_pretty(v, parts, level)` | append the output to a `list[str]` |
| `sj_quote(s)`, `SJ_HEX` | the JSON string literal of `s`, and the hex digits it uses |
| `sj_float_text(tok)`, `sj_f32_text(x)` | the text printed for an f64 token and for an f32 value |
