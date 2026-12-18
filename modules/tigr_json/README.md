# tigr_json

JSON for Tigr: a bounded decoder for one object or array, and a value tree that parses and writes the way serde_json does. No module dependencies. Verified on Windows x64.

## Install

```
daomai install tigr_json
```

## Quick start

```tigr
from tigr_json import parse_object

def main() -> None:
    doc = parse_object('{"name":"Alice","age":30}')
    if doc.error_code == 0:
        print(doc.text("name", ""))    # Alice
        print(doc.integer("age", 0))   # 30

main()
```

## Imports

| Import | Gives | Page |
|---|---|---|
| `tigr_json` | `parse_object`, `parse_array` with size and depth limits | [Bounded decoding](tigr_json/docs/bounded-decoding.md) |
| `tigr_json_value` | `sj_parse`, value building, compact and pretty writers | [Value tree](tigr_json/docs/value-tree.md) |
| `tigr_json_value` | `SjDec` and `sj_dec_*` field readers | [Typed readers](tigr_json/docs/typed-readers.md) |

Full index: [tigr_json/docs/README.md](tigr_json/docs/README.md). Licence: [MIT](tigr_json/LICENSE).
