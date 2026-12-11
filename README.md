# tigr-anything

Record CLI captures and check whether a candidate matches the original's exit status, stdout and stderr byte for byte. The Tigr package exposes `anything` and uses the built-in `fs` module for recordings and manifest discovery.

## Install and use

```sh
daomai install tigr-anything
```

Save this released API example as `app.tg` and run `daomai run app.tg`. Windows x64 and Linux x64 are the verified release targets.

```tigr
from anything import Difference, compare_result

original: list[int] = [55, 10]
candidate: list[int] = [56, 10]
empty: list[int] = []
result: Difference = compare_result(0, 0, original, candidate, empty, empty)
print(result.channel)
print(result.offset)
```

The example prints `stdout` and `0`. An empty channel means all three fields matched. The comparison preserves binary bytes, line endings and output order.

## CLI workflow in this checkout

The workflow and native process APIs first appear in v0.1.2. Version v0.1.1 provides the three comparison exports. For source use, place the `anything/` directory inside the consumer's `modules/` directory or pass the checkout as a `--path` option.

1. Call `plan_cli(root, entry_point)` to find known root manifests and list the steps for the selected entry point.
2. Run the original with representative argument lists and stdin bytes. Give each completed capture a unique ID. Store all captures in one file with `write_recording`.
3. Load the file with `read_recording`. Run the candidate on each recorded argv and stdin, then compare the candidate captures with `compare_suite`.
4. Require an empty mismatch list. The [sample checker](examples/check_recordings.tg) returns 0 for a full match, 1 for a mismatch and 2 for usage or format errors.

Treat launch failures and timeouts as failed runs. Recordings are in-memory, versioned binary snapshots for bounded test suites. Keep golden snapshots under version control if changes to the reference need review. Serialize writers and use a fresh destination when replacing an important recording, since the filesystem write is direct.

The [upstream acceptance matrix](planning/UPSTREAM.md) describes coverage and remaining work for project analysis, profiling, function bridges, HTTP, side effects and the full application acceptance gate.

## Native process capture

Import `run_process` from `anything.process_windows` for Windows x64 or `anything.process_linux` for glibc Linux x64. Build the caller with `daomai build`. These two adapters only run as native executables. The comparison and recording APIs also run in the interpreter.

```tigr
from anything import ProcessResult
from anything.process_linux import run_process

result: ProcessResult = run_process("/usr/bin/printf", ["%s", "hello"], [], 1000)
assert result.kind == "exit" and result.capture.status == 0
assert result.capture.stdout == [104, 101, 108, 108, 111]
```

Pass an executable path with a directory component, an argument list excluding the executable, stdin as bytes, and a timeout in milliseconds. The runner launches directly and inherits the environment and working directory. Windows uses Microsoft CRT quoting. Linux maps a signal death to a negative status. Windows returns the 32-bit exit status as a signed integer.

Only `kind == "exit"` has a completed capture. Other outcomes are `timeout`, `launch`, `invalid` and `io`. Read `operation` and `code` for diagnostics. A timeout terminates and waits for the direct child. Descendant management and filesystem isolation remain with the caller. Stream backing is seekable on both platforms. Each returned output stream and stdin are limited to 16 MiB. The output size is checked after the child exits. Use a trusted executable that treats these handles as streams.

## API reference

Import each symbol with `from anything import <name>`.

| API | Behavior |
| --- | --- |
| `Difference(channel: str, offset: int)` | A channel of `exit`, `stdout`, `stderr` or `""` for a match. The offset is `-1` when no byte position applies. |
| `first_difference(expected: list[int], actual: list[int]) -> int` | Return the first unequal byte index, the shorter length for a prefix mismatch, or `-1` for equality. |
| `compare_result(expected_exit, actual_exit, expected_stdout, actual_stdout, expected_stderr, actual_stderr) -> Difference` | Check exit status, stdout and stderr in that order. |
| `CliPlan(manifests, entry_point, steps)`, `plan_cli(root: str, entry_point: str) -> CliPlan` | Inventory recognized manifest filenames in the project root and plan a caller-selected CLI entry point. |
| `Capture(status: int, stdout: list[int], stderr: list[int])`, `CliCase(name: str, args: list[str], stdin: list[int], result: Capture)` | Associate a completed capture with a case ID and inputs. `args` excludes the executable. Treat the supplied lists as read-only. |
| `write_recording(path: str, cases: list[CliCase])`, `read_recording(path: str) -> list[CliCase]` | Persist or load a complete suite. The format preserves Unicode arguments, empty arguments and arbitrary byte streams. Exit status must fit in a signed 32-bit integer. Invalid format or duplicate IDs raise `ValueError`. |
| `CaseMismatch(name: str, channel: str, offset: int)`, `compare_suite(reference, candidate) -> list[CaseMismatch]` | Compare complete suites by ID. Reports missing or unexpected IDs, changed argv or stdin, and the first difference in each result. Empty reference suites or invalid IDs raise `ValueError`. |
| `run_process(executable: str, args: list[str], stdin: list[int], timeout_ms: int) -> ProcessResult` | Capture a native direct child using the platform module. The call waits for exit or timeout and returns a typed outcome. |

## Verify from source

Use a scratch working directory. In these commands, `SOURCE` is a path to the module checkout. The fixture harness uses Python 3.

```sh
python3 SOURCE/tests/capture_fixture.py original .
daomai run --path SOURCE SOURCE/tests/comparison.tg
daomai run --path SOURCE SOURCE/tests/workflow.tg -- record
python3 SOURCE/tests/capture_fixture.py replay .
daomai run --path SOURCE SOURCE/tests/workflow.tg
daomai build SOURCE/tests/workflow.tg --path SOURCE --release -o workflow
./workflow
daomai build SOURCE/examples/check_recordings.tg --path SOURCE --release -o check-recordings
./check-recordings reference.tac matching.tac
./check-recordings reference.tac regressed.tac
```

On Windows use `python` and give native outputs the `.exe` extension. With a standalone compiler executable, add `--path` for the compiler source directory containing `rt/` if the runtime support files cannot be found. The regression command should return 1 and report one mismatch for each output channel and the exit status.

For the native process suite, build `SOURCE/tests/process_runner.tg` with `--path SOURCE` and `--path SOURCE/tests/process/linux` or `--path SOURCE/tests/process/windows`. Run the resulting executable with the Python 3 executable path and `SOURCE/tests/fixtures/echo_cli.py` as its two arguments. The fixture verifies argument boundaries, binary streams larger than 64 KiB, timeouts, error reporting and empty stdin.

See the [module map](MODULE_MAP.md) for source ownership and imports. Available under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE).
