# CLI workflow contract

`anything` is the public import. Keep the three comparison exports compatible. Keep the comparison independent of I/O. The recorder owns the versioned binary layout and the replay API accepts completed captures. Callers treat launch errors and timeouts as failed runs. Capture lists should be treated as read-only once supplied.

Compare golden and candidate cases by ID. A complete match requires a nonempty reference, unique IDs on both sides, the same inputs, and equality of exit status and both byte streams. A caller that already has candidate captures can compare suites directly. The sample command maps match/mismatch/format error to 0/1/2.

Use the platform process runner from native callers. Keep platform imports out of the initializer so the interpreter can load the portable API. Use only `kind == "exit"` to construct a recorded result. Windows assigns a suspended process to a job before resuming it. Linux runs a dedicated subreaper and reaps its direct and adopted children. Preserve the root status and read output only after all descendants exit, or report a timeout after termination.

Native suite recording compares two runs on the exact same inputs before publishing a complete snapshot through an exclusive staging file and same-directory rename. Replay continues across per-case failures. The command prefix is set separately from the recorded case arguments. Use `tests/` for fixtures, keep build products and run evidence in external scratch, and record task IDs in this module's `planning/tasks/`.

See the [upstream acceptance matrix](../UPSTREAM.md) for named behavior checks and work outside the current CLI boundary.
