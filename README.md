# tigr-anything

A pure Tigr comparison library for gradual application ports. Run the original and the port on the same fixtures, then compare exit status, stdout and stderr. The result names the first mismatching channel and the byte offset where applicable.

```sh
daomai install tigr-anything
```

The distribution exposes `anything.tg` as `anything` and has no runtime module dependencies. Save this as `app.tg` and run `daomai run app.tg`.

```tigr
from anything import Difference, compare_result

original: list[int] = [55, 10]
candidate: list[int] = [56, 10]
empty: list[int] = []
result: Difference = compare_result(0, 0, original, candidate, empty, empty)
print(result.channel)
print(result.offset)
```

The example reports `stdout` and offset `0`. An empty channel means all recorded fields matched. The comparison preserves binary bytes, line endings and output order. Use an empty array for an empty stream. Keep credentials and private inputs out of shared fixtures.

```sh
daomai run --strict --path . tests/comparison.tg
daomai build tests/comparison.tg --path . --release -o comparison-test
./comparison-test
```

On Windows use `comparison-test.exe` as the build output. Tested on Windows and Linux x64 with DaoMai 0.2.1. Process orchestration and profiling remain caller responsibilities in this release.

The workflow is inspired by [Rust Anything](https://github.com/erkamyaman/rust-anything). The source is available under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE).
## API reference

Import each symbol with `from anything import <name>`.

| API | Behavior |
| --- | --- |
| `first_difference(expected: list[int], actual: list[int]) -> int` | Return the first zero-based unequal byte position. If the shorter stream is a prefix, return its length. Return `-1` when the streams match. |
| `compare_result(expected_exit, actual_exit, expected_stdout, actual_stdout, expected_stderr, actual_stderr) -> Difference` | Check exit status, stdout and stderr in that order. Exit statuses are integers and output streams are `list[int]`. |
| `Difference(channel: str, offset: int)` | Result with `channel` equal to `exit`, `stdout`, `stderr` or `""` for a match. The offset is `-1` for exit-status differences or a match. |


## Module map

See [MODULE_MAP.md](MODULE_MAP.md) for source ownership, public API signatures and import/dependency edges.

