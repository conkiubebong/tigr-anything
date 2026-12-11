# Module map

Distribution `tigr-anything`, public import `anything`.

| Owner | Public API | Imports |
| --- | --- | --- |
| `anything/__init__.tg` | Compatibility exports, CLI workflow and process result | `.cases`, `.cli_workflow`, `.comparison`, `.process_result`, `.project`, `.recording`, `.replay` |
| `anything/cases.tg` | `Capture`, `CliCase` | None |
| `anything/comparison.tg` | `Difference`, `first_difference`, `compare_result` | None |
| `anything/project.tg` | `CliPlan`, `plan_cli` | Built-in `fs` |
| `anything/recording.tg` | `read_recording`, `write_recording` | Built-in `fs`, `.cases` |
| `anything/replay.tg` | `CaseMismatch`, `compare_suite` | `.cases`, `.comparison` |
| `anything/process_result.tg` | `ProcessResult`; shared input validation | `.cases` |
| `anything/process_windows.tg` | Windows x64 `run_process` | Built-in `mem`, `kernel32.dll`, `.cases`, `.process_result`, `.process_windows_job` |
| `anything/process_windows_job.tg` | Windows Job Object internals | Built-in `mem`, `kernel32.dll` |
| `anything/process_linux.tg` | glibc Linux x64 `run_process` | Built-in `mem`, `libc.so.6`, `.cases`, `.process_result`, `.process_linux_tree` |
| `anything/process_linux_tree.tg` | Linux subreaper internals | Built-in `mem`, `libc.so.6`, `.cases`, `.process_result` |
| `anything/cli_workflow.tg` | `CliInvocation`, `CliWorkflowResult`, `CliRunFailure` | `.cases`, `.process_result`, `.replay` |
| `anything/cli_windows.tg` | Windows `record_cli` and `replay_cli` | `.cases`, `.cli_workflow`, `.process_windows`, `.process_result`, `.recording` |
| `anything/cli_linux.tg` | Linux `record_cli` and `replay_cli` | `.cases`, `.cli_workflow`, `.process_linux`, `.process_result`, `.recording` |

The byte comparison has no filesystem or process dependency. The recording module owns the on-disk format. The replay module validates and compares captures from the original and the candidate.
