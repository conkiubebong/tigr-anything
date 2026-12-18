# tigr_json documentation

The module has two independent imports. Pick by what you need to do.

| You want to | Import | Page |
|---|---|---|
| Read a few members of a small, untrusted object or array, with byte and depth limits | `tigr_json` | [Bounded decoding](bounded-decoding.md) |
| Parse any JSON value, build one, or print it as serde_json does | `tigr_json_value` | [Value tree](value-tree.md) |
| Read a parsed object into typed fields with serde-like rules | `tigr_json_value` | [Typed readers](typed-readers.md) |
| Fix a parse or decode that fails | | [Troubleshooting](troubleshooting.md) |
| Check which platforms were tested | | [Platforms](platforms.md) |
| Change the module or run its tests | | [Development](development.md) |

Install with `daomai install tigr_json`. The module has no dependencies on other modules.
