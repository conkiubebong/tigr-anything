# Module map

Distribution `tigr-anything`, public import `anything`.

## Capabilities

Install with `daomai install tigr-anything`. The verified targets are Windows x64 and glibc Linux x64. Runnable examples and scope are in the [README](README.md).

| Capability | Entry point | Source owner |
| --- | --- | --- |
| Python source analysis, import dependency graph, cycle grouping, and migration ranking | `anything.analyze_python_project`, `PythonPortPlan`, `PythonUnit`, `PortGroup` | `python_project.tg`, `python_scan.tg`, `analysis_graph.tg`, `port_plan.tg` |
| Manifest inventory and basic CLI planning | `anything.plan_cli` | `project.tg` |
| Compare binary process results and save or load recorded cases | `anything.compare_result`, `compare_suite`, `read_recording`, `write_recording` | `comparison.tg`, `replay.tg`, `recording.tg` |
| Run native executables and terminate descendant processes on timeout | `anything.process_windows.run_process` or `anything.process_linux.run_process` | Platform process and tree modules below |
| Record original cases twice, publish stable captures, and replay every candidate case | `record_cli` and `replay_cli` in `anything.cli_windows` or `anything.cli_linux` | Platform CLI adapters and `cli_workflow.tg` |

## Source and dependencies

| Owner | Public API | Imports |
| --- | --- | --- |
| `anything/__init__.tg` | Compatibility exports, Python analysis, CLI workflow and process result | `.cases`, `.cli_workflow`, `.comparison`, `.process_result`, `.port_plan`, `.python_project`, `.project`, `.recording`, `.replay` |
| `anything/cases.tg` | `Capture`, `CliCase` | None |
| `anything/comparison.tg` | `Difference`, `first_difference`, `compare_result` | None |
| `anything/project.tg` | `CliPlan`, `plan_cli` | Built-in `fs` |
| `anything/python_project.tg` | `analyze_python_project` | Built-in `fs`, `.analysis_graph`, `.port_plan`, `.python_scan` |
| `anything/python_scan.tg` | Python lexical facts and static import scanner internals | None |
| `anything/analysis_graph.tg` | Directed dependency condensation and wave assignment internals | None |
| `anything/port_plan.tg` | `PortGroup`, `PythonPortPlan`, `PythonUnit`; ranking policy | None |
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
