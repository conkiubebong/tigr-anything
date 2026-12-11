# Module map

Public API and dependency map for **tigr-anything**, checked against `anything.tg`.

- Distribution/import identifiers: `anything`

## Source ownership

- `anything.tg`

## Public API

- `anything.tg` — `first_difference(expected: list[int], actual: list[int])`
- `anything.tg` — `compare_result(expected_exit, actual_exit, expected_stdout, actual_stdout, expected_stderr, actual_stderr) -> Difference`
- `anything.tg` — `Difference(channel: str, offset: int)`

`compare_result` calls `first_difference` for each output stream and constructs a `Difference` for the first mismatch or a match.

## Dependencies

- No import edges found.
