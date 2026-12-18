# Development

## Layout

| Path | Content |
|---|---|
| `tigr_json/__init__.tg` | the `tigr_json` import: bounded decoder |
| `tigr_json_value.tg` | the `tigr_json_value` import: value tree, writers, typed readers |
| `tigr_json/docs/` | this documentation |
| `tests/` | tests, benchmark and golden data |

The two imports do not depend on each other. See the [module map](../MODULE_MAP.md).

## Tests

The test kit needs `hexcodec` from tigr_bytesutil. From the repository root:

```
powershell -ExecutionPolicy Bypass -File tests\run_tests.ps1 -BytesUtil <folder with hexcodec.tg>
daomai run --path . tests/json_probe.tg
```

`run_tests.ps1` builds and runs `test_json_value.tg` (parser and writers against serde_json values in `golden_json.tg`) and `test_f32.tg` (f32 text and typed readers against `golden_f32.txt` and `golden_dec.txt`). `json_probe.tg` tests the bounded decoder.

## Golden data

`tests/gen_f32` writes `golden_f32.txt` and `golden_dec.txt` with serde_json 1.0.157:

```
cargo run -- <output folder>
```

## Benchmark

`tests/json_benchmark.tg` parses one small object 10000 times:

```
daomai build tests/json_benchmark.tg -o json_benchmark.exe --path .
```
