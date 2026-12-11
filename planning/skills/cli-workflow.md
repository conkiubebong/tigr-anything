# CLI workflow contract

`anything` is the public import. Keep the three comparison exports compatible. Keep the comparison independent of I/O. The recorder owns the versioned binary layout and the replay API accepts completed captures. Callers treat launch errors and timeouts as failed runs. Capture lists should be treated as read-only once supplied.

Compare golden and candidate cases by ID. A complete match requires a nonempty reference, unique IDs on both sides, the same inputs, and equality of exit status and both byte streams. A caller that already has candidate captures can compare suites directly. The sample command maps match/mismatch/format error to 0/1/2.

Use the platform process runner from native callers. Keep the platform imports out of the package initializer so the interpreter can still load the portable API. Use only `kind == "exit"` to construct a recorded result. Both platform runners own and close the direct child's handles. A timeout applies to the direct child. Use the existing `tests/` tree for fixtures, keep build products and run evidence in ignored or external scratch, and record task IDs in this module's `planning/tasks/`.

See the [upstream acceptance matrix](../UPSTREAM.md) for named behavior checks and work outside the current CLI boundary.
