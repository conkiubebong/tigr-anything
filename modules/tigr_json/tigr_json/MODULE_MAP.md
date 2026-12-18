# Module map

Distribution `tigr_json` installs with `daomai install tigr_json`. It has no module dependencies. User documentation is in [docs/](docs/README.md).

## Source ownership

| Import | Source |
| --- | --- |
| `tigr_json` | `tigr_json/__init__.tg` |
| `tigr_json_value` | `tigr_json_value.tg` |

## Capabilities

| Capability | Public API |
| --- | --- |
| Validate complete JSON containers and enforce UTF-8 size and nesting bounds | `parse_object`, `parse_array` |
| Decode Unicode strings, signed integers and booleans with a caller-provided fallback | `JsonObject.text`, `JsonObject.integer`, `JsonObject.boolean` |
| Inspect raw nested tokens and enumerate array size | `JsonObject.has`, `JsonObject.raw`, `JsonArray.raw`, `JsonArray.size` |
| Parse any value into a tree, serde_json compatible | `sj_parse`, `sj_parse_bytes`, `SjVal`, `SjResult` |
| Build and write compact or pretty JSON | `sj_null`, `sj_bool`, `sj_int`, `sj_str`, `sj_f32`, `sj_f64`, `sj_arr`, `sj_map`, `sj_struct`, `sj_push`, `sj_set`, `sj_dumps`, `sj_dumps_pretty` |
| serde-like typed readers | `SjDec`, `sj_dec_*`, `sj_is_null` |

## Dependencies

No import edges.
