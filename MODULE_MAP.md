# Module map

`tigr-anything` is an AI agent toolkit for producing and verifying standalone Tigr ports. It includes the Skill at `skills/tigr-anything/SKILL.md`, the native CLI at `cli/native.tg`, the MCP server at `mcp/main.tg` and the Codex plugin at `.codex-plugin/plugin.json`. These tools share the Tigr core under `anything/`. The lightweight analysis and comparison CLI entry is `cli/main.tg`.

CLI verification accepts an executable original from any language. The Python profiling adapter measures Python originals. Final acceptance runs the standalone Tigr executable or calls the direct Tigr import with the original implementation and its runtime absent. The optional Python bridge is an experiment outside this acceptance workflow.

## Capabilities

Install the **core API** with `daomai install tigr-anything` and `import anything`. The [portable toolkit bundle](README.md#portable-toolkit-zip) delivers the native CLI, MCP server, Skill and plugin configuration. The verified targets are Windows x64 and glibc Linux x64. Runnable examples and scope are in the [README](README.md).

| Capability | Entry point | Source owner |
| --- | --- | --- |
| Rust crate source discovery, explicit module references, cycle grouping, and port waves | CLI `analyze-rust` or `anything.analyze_rust_project`, `RustPortPlan`, `RustUnit` | `cli/main.tg`, `rust_project.tg`, `rust_scan.tg`, `analysis_graph.tg` |
| Inventory a Cargo workspace and rank ready packages by declared or target-resolved dependency waves | Native CLI `analyze-rust-workspace`, with optional `--target` and Cargo feature options | `cli/c_analysis.tg` | Native GCC dependency scan for selected units | `anything.process_result`, `c_inventory`, `c_workspace`, `json_wire`, `make_dependencies`, platform `workflow_host` |
| `tooling/c_inventory.tg` | Validate project files, include directories, macro definitions and header ownership | Built-in `fs`, `json_wire`, `tigr_json` |
| `tooling/make_dependencies.tg` | Decode one escaped GCC Make dependency rule | None |
| `tooling/c_workspace.tg` | Classify headers, build a unit graph and rank migration groups | `anything.analysis_graph`, `anything.port_plan`, `c_inventory`, `json_wire`, `port_plan_json` |
| `cli/cargo_analysis.tg`, `tooling/cargo_workspace.tg`, `tooling/cargo_resolution.tg`, `tooling/cargo_workspace_json.tg` |
| Collect compiler-selected C/C++ user includes, group owner cycles and rank port starters | Native CLI `analyze-c` with GCC and a JSON unit inventory | `cli/c_analysis.tg`, `tooling/c_inventory.tg`, `tooling/make_dependencies.tg`, `tooling/c_workspace.tg` |
| Build a standalone native toolkit bundle with CLI, MCP, plugin and Skill | `packaging/build_portable.py` on Windows x64 or glibc Linux x64 | `packaging/`, `cli/native.tg`, `mcp/main.tg` |
| Agent tool discovery, compiler MCP capability probe (`daomai mcp --json`), Rust, Go and Python source analysis, saved Python profile ranking and saved recording comparison over MCP stdio | `compiler_capabilities`, `analyze_rust`, `analyze_go`, `analyze_python`, `rank_python_profile`, `diff_recordings`, `diff_library_recordings` through `tigr-anything-mcp` and the local Codex plugin | `mcp/main.tg`, `mcp/session.tg`, `tooling/json_wire.tg`, `anything/tool_reports.tg` |
| Record a JSON CLI suite, replay both executables against one snapshot, and gate elapsed time, CPU time, or peak RSS | Native `tigr-anything record`, `replay`, and `gate` | `cli/native.tg`, `cli/case_manifest.tg`, platform workflow and benchmark modules |
| Record and replay repeatable HTTP cases with exact method, path, headers and body | Native CLI `record-http`, `replay-http` | `cli/c_analysis.tg` | Native GCC dependency scan for selected units | `anything.process_result`, `c_inventory`, `c_workspace`, `json_wire`, `make_dependencies`, platform `workflow_host` |
| `tooling/c_inventory.tg` | Validate project files, include directories, macro definitions and header ownership | Built-in `fs`, `json_wire`, `tigr_json` |
| `tooling/make_dependencies.tg` | Decode one escaped GCC Make dependency rule | None |
| `tooling/c_workspace.tg` | Classify headers, build a unit graph and rank migration groups | `anything.analysis_graph`, `anything.port_plan`, `c_inventory`, `json_wire`, `port_plan_json` |
| `cli/cargo_analysis.tg` | Offline Cargo metadata process and workspace report command | Built-in `fs`, `anything.process_result`, `cargo_resolution`, `cargo_workspace`, `cargo_workspace_json`, `json_wire`, platform `workflow_host` |
| `tooling/cargo_workspace.tg` | Cargo package and source inventory, default reachability, dependency waves and risk-ranked starters | `anything.analysis_graph`, `anything.port_plan`, `anything.rust_project`, `cargo_resolution`, `json_wire`, `tigr_json` |
| `tooling/cargo_resolution.tg` | Validate target and feature selection, read Cargo resolution nodes and check required features | `json_wire`, `tigr_json` |
| `tooling/cargo_workspace_json.tg` | Machine-readable Cargo workspace report | `cargo_resolution`, `cargo_workspace`, `json_wire`, `port_plan_json` |
| `cli/http_case_manifest.tg`, `cli/http_commands.tg`, `cli/http_worker.tg`, platform `http_io.tg` |
| Compare dynamic response UUIDs while preserving the saved wire bytes | HTTP case manifest `"normalize": "uuids"` for `record-http` and `replay-http`, including their managed variants | `cli/c_analysis.tg` | Native GCC dependency scan for selected units | `anything.process_result`, `c_inventory`, `c_workspace`, `json_wire`, `make_dependencies`, platform `workflow_host` |
| `tooling/c_inventory.tg` | Validate project files, include directories, macro definitions and header ownership | Built-in `fs`, `json_wire`, `tigr_json` |
| `tooling/make_dependencies.tg` | Decode one escaped GCC Make dependency rule | None |
| `tooling/c_workspace.tg` | Classify headers, build a unit graph and rank migration groups | `anything.analysis_graph`, `anything.port_plan`, `c_inventory`, `json_wire`, `port_plan_json` |
| `cli/cargo_analysis.tg` | Offline Cargo metadata process and workspace report command | Built-in `fs`, `anything.process_result`, `cargo_resolution`, `cargo_workspace`, `cargo_workspace_json`, `json_wire`, platform `workflow_host` |
| `tooling/cargo_workspace.tg` | Cargo package and source inventory, default reachability, dependency waves and risk-ranked starters | `anything.analysis_graph`, `anything.port_plan`, `anything.rust_project`, `cargo_resolution`, `json_wire`, `tigr_json` |
| `tooling/cargo_resolution.tg` | Validate target and feature selection, read Cargo resolution nodes and check required features | `json_wire`, `tigr_json` |
| `tooling/cargo_workspace_json.tg` | Machine-readable Cargo workspace report | `cargo_resolution`, `cargo_workspace`, `json_wire`, `port_plan_json` |
| `cli/http_case_manifest.tg`, `cli/http_normalization.tg` |
| Compare JSON bodies by structure, including newline-delimited objects and arrays | HTTP case manifest `"normalize": "key-order"` or `"normalize": "json"` | `cli/c_analysis.tg` | Native GCC dependency scan for selected units | `anything.process_result`, `c_inventory`, `c_workspace`, `json_wire`, `make_dependencies`, platform `workflow_host` |
| `tooling/c_inventory.tg` | Validate project files, include directories, macro definitions and header ownership | Built-in `fs`, `json_wire`, `tigr_json` |
| `tooling/make_dependencies.tg` | Decode one escaped GCC Make dependency rule | None |
| `tooling/c_workspace.tg` | Classify headers, build a unit graph and rank migration groups | `anything.analysis_graph`, `anything.port_plan`, `c_inventory`, `json_wire`, `port_plan_json` |
| `cli/cargo_analysis.tg` | Offline Cargo metadata process and workspace report command | Built-in `fs`, `anything.process_result`, `cargo_resolution`, `cargo_workspace`, `cargo_workspace_json`, `json_wire`, platform `workflow_host` |
| `tooling/cargo_workspace.tg` | Cargo package and source inventory, default reachability, dependency waves and risk-ranked starters | `anything.analysis_graph`, `anything.port_plan`, `anything.rust_project`, `cargo_resolution`, `json_wire`, `tigr_json` |
| `tooling/cargo_resolution.tg` | Validate target and feature selection, read Cargo resolution nodes and check required features | `json_wire`, `tigr_json` |
| `tooling/cargo_workspace_json.tg` | Machine-readable Cargo workspace report | `cargo_resolution`, `cargo_workspace`, `json_wire`, `port_plan_json` |
| `cli/http_case_manifest.tg`, `cli/http_normalization.tg`, `cli/http_json.tg` |
| Run ordered HTTP flows using JSON response values as later path segments and assert same-run references | HTTP case manifest `flow.expect_status`, `flow.capture`, and `flow.response_refs` | `cli/c_analysis.tg` | Native GCC dependency scan for selected units | `anything.process_result`, `c_inventory`, `c_workspace`, `json_wire`, `make_dependencies`, platform `workflow_host` |
| `tooling/c_inventory.tg` | Validate project files, include directories, macro definitions and header ownership | Built-in `fs`, `json_wire`, `tigr_json` |
| `tooling/make_dependencies.tg` | Decode one escaped GCC Make dependency rule | None |
| `tooling/c_workspace.tg` | Classify headers, build a unit graph and rank migration groups | `anything.analysis_graph`, `anything.port_plan`, `c_inventory`, `json_wire`, `port_plan_json` |
| `cli/cargo_analysis.tg` | Offline Cargo metadata process and workspace report command | Built-in `fs`, `anything.process_result`, `cargo_resolution`, `cargo_workspace`, `cargo_workspace_json`, `json_wire`, platform `workflow_host` |
| `tooling/cargo_workspace.tg` | Cargo package and source inventory, default reachability, dependency waves and risk-ranked starters | `anything.analysis_graph`, `anything.port_plan`, `anything.rust_project`, `cargo_resolution`, `json_wire`, `tigr_json` |
| `tooling/cargo_resolution.tg` | Validate target and feature selection, read Cargo resolution nodes and check required features | `json_wire`, `tigr_json` |
| `tooling/cargo_workspace_json.tg` | Machine-readable Cargo workspace report | `cargo_resolution`, `cargo_workspace`, `json_wire`, `port_plan_json` |
| `cli/http_case_manifest.tg`, `cli/http_flow.tg`, `cli/http_flow_json.tg` |
| Launch and reap an HTTP service per sweep, seed named files, and wait for application readiness | Native CLI `record-http-app`, `replay-http-app`, `--seed FILE`, `--ready-path PATH` | `cli/http_commands.tg`, `cli/http_seed.tg`, platform `http_service.tg` and `http_workspace_io.tg` |
| Compare saved HTTP responses by status, relevant headers and decoded body bytes | CLI `diff-http`, `anything.decode_http_response`, `anything.compare_http_response` | `anything/http_response.tg`, `anything/tool_reports.tg`, `cli/portable_commands.tg` |
| CLI command for comparing saved recordings | `tigr-anything diff` | `cli/main.tg`, `recording.tg`, `replay.tg` |
| Go module package inventory, local import graph and dependency-first migration waves | CLI `analyze-go`, MCP `analyze_go`, or `anything.analyze_go_project`, `anything.analyze_go_target`, `GoPortPlan`, `GoPackage` | `go_project.tg`, `go_build.tg`, `go_scan.tg`, `analysis_graph.tg`, `port_plan.tg` |
| Match Go filename suffixes and build constraints for a target | `anything.matches_go_file` | `go_build.tg` |
| Python source analysis, import dependency graph, cycle grouping, and migration ranking | CLI `analyze-python`, MCP `analyze_python`, or `anything.analyze_python_project`, `PythonPortPlan`, `PythonUnit`, `PortGroup` | `python_project.tg`, `python_scan.tg`, `analysis_graph.tg`, `port_plan.tg` |
| Collect Go benchmark CPU samples and rank functions by self time, with cumulative time and caller edges | Native CLI `profile-go`, `rank-go-profile`, or `anything.decode_go_cpu_profile` | `cli/go_profile_capture.tg`, `cli/go_profile_command.tg`, `anything/go_profile.tg` |
| Python workload profiling, function and caller timing, and measured hotspot ranking | Native CLI `profile-python`, MCP `rank_python_profile` for saved stats, or `profile_python` in `anything.profile_windows` or `anything.profile_linux`. Portable entry points `anything.read_python_pstats` and `anything.rank_python_profile`. | `cli/profile_commands.tg`, `profile_windows.tg`, `profile_linux.tg`, `pstats_marshal.tg`, `python_pstats.tg`, `python_profile.tg` |
| Generate an opt-in Python-to-native-Tigr bridge for signed integer functions | Source preview. `anything.generate_python_i64_bridge`, `PythonI64Function`, `PythonI64BridgeSources`. The generated Python wrapper requires CPython `ctypes`. | `python_bridge.tg`, `python_bridge_abi.tg` |
| Manifest inventory and basic CLI planning | `anything.plan_cli` | `project.tg` |
| Compare binary process results and save or load recorded cases | `anything.compare_result`, `compare_suite`, `read_recording`, `write_recording` | `comparison.tg`, `replay.tg`, `recording.tg` |
| Run native executables and terminate descendant processes on timeout | `anything.process_windows.run_process` or `anything.process_linux.run_process` | Platform process and tree modules below |
| Record original cases twice, publish stable captures, and replay every candidate case | `record_cli` and `replay_cli` in `anything.cli_windows` or `anything.cli_linux` | Platform CLI adapters and `cli_workflow.tg` |
| Verify a directly imported port against library call observations, including results, errors, argument mutations, stdout and stderr | Source preview. `anything.I64UnitCase`, `anything.I64UnitOutcome`, `anything.verify_i64_unit`. | `library_verify.tg` |
| Record a stable library suite, replay its saved inputs, or diff two suites | CLI `record-library`, `verify-library`, `diff-library`; MCP `diff_library_recordings` | `cli/library_commands.tg`, `cli/library_manifest.tg`, `library_recording.tg` |
| Automatically capture exact output, mutation vector and outcome from a native library harness | `capture_i64_unit` in `anything.library_windows` or `anything.library_linux`, `anything.encode_i64_call_footer` | `library_call.tg`, `library_windows.tg`, `library_linux.tg` |
| Compare elapsed time, CPU time and peak resident memory for a Rust or other CLI baseline and a Tigr candidate after validating every run | Source preview. `benchmark_cli` in `anything.benchmark_windows` or `anything.benchmark_linux`. Use `anything.gate_cli_benchmark` for elapsed time and `anything.gate_cli_resource` for CPU or RSS. | `benchmark.tg`, `benchmark_windows.tg`, `benchmark_linux.tg` |

## Source and dependencies

| Owner | Public API | Imports |
| --- | --- | --- |
| `anything/__init__.tg` | Compatibility exports, CLI benchmark and library verification APIs, Python adapters, CLI workflow and process result | `.cases`, `.benchmark`, `.cli_workflow`, `.comparison`, `.process_result`, `.library_call`, `.library_recording`, `.library_verify`, `.port_plan`, `.python_project`, `.python_pstats`, `.python_profile`, `.python_bridge`, `.project`, `.recording`, `.replay`, `.go_build`, `.go_project`, `.go_profile`, `.rust_project`, `.http_response` |
| `cli/main.tg` | Portable CLI entry | Built-in `sys`, `portable_commands` |
| `cli/portable_commands.tg` | Shared analysis and recording diff CLI | `anything`, `anything.tool_reports` |
| `cli/native.tg` | Native CLI including C/C++ and Cargo workspace analysis, saved-reference gates, profiling and HTTP workflows | Built-in `fs`, `sys`, `anything`, `c_analysis`, `case_manifest`, `cargo_analysis`, `library_commands`, `portable_commands`, `profile_commands`, `go_profile_command`, `go_profile_capture`, `http_case_manifest`, `http_commands`, `http_seed`, `http_worker`, platform `workflow_host`, `toolkit_version` |
| `cli/c_analysis.tg` | Native GCC dependency scan for selected units | `anything.process_result`, `c_inventory`, `c_workspace`, `json_wire`, `make_dependencies`, platform `workflow_host` |
| `tooling/c_inventory.tg` | Validate project files, include directories, macro definitions and header ownership | Built-in `fs`, `json_wire`, `tigr_json` |
| `tooling/make_dependencies.tg` | Decode one escaped GCC Make dependency rule | None |
| `tooling/c_workspace.tg` | Classify headers, build a unit graph and rank migration groups | `anything.analysis_graph`, `anything.port_plan`, `c_inventory`, `json_wire`, `port_plan_json` |
| `cli/cargo_analysis.tg` | Offline Cargo metadata process and workspace report command | Built-in `fs`, `anything.process_result`, `cargo_resolution`, `cargo_workspace`, `cargo_workspace_json`, `json_wire`, platform `workflow_host` |
| `tooling/cargo_workspace.tg` | Cargo package and source inventory, default reachability, dependency waves and risk-ranked starters | `anything.analysis_graph`, `anything.port_plan`, `anything.rust_project`, `cargo_resolution`, `json_wire`, `tigr_json` |
| `tooling/cargo_resolution.tg` | Validate target and feature selection, read Cargo resolution nodes and check required features | `json_wire`, `tigr_json` |
| `tooling/cargo_workspace_json.tg` | Machine-readable Cargo workspace report | `cargo_resolution`, `cargo_workspace`, `json_wire`, `port_plan_json` |
| `cli/http_case_manifest.tg` | Validate HTTP case JSON and serialize exact requests | Built-in `fs`, `anything.cli_workflow`, `case_manifest`, `json_wire`, `tigr_json` |
| `cli/http_commands.tg` | Repeated capture, semantic comparison and publication of HTTP suites | Built-in `fs`, `anything`, `anything.cli_workflow`, `anything.process_result`, `anything.recording`, `http_case_manifest`, `http_flow`, `http_normalization`, `http_seed`, platform `http_io`, `http_service` and `workflow_host` |
| `cli/http_flow.tg` | Validate a flow, render bound path segments and check response references | `anything`, `anything.cli_workflow`, `http_flow_json`, `json_wire`, `tigr_json` |
| `cli/http_flow_json.tg` | Resolve response pointers and project only validated scalar references | `json_wire`, `tigr_json` |
| `cli/http_normalization.tg` | Apply saved HTTP comparison policy to decoded response fields | `anything`, `http_json`, `json_wire` |
| `cli/http_json.tg` | Compare structured JSON bodies and line-delimited records without changing the wire captures | `json_wire`, `tigr_json` |
| `cli/http_seed.tg` | Validate a snapshot manifest and create new workspace files from saved bytes | Built-in `fs`, `json_wire`, `tigr_json`, platform `http_workspace_io` |
| `cli/{windows,linux}/http_workspace_io.tg` | Canonical path resolution and bounded native seed I/O | Built-in `mem`, platform process runner internals, Windows `http_io` or Linux `json_wire` |
| `cli/{windows,linux}/http_service.tg` | Native service launch, readiness clock and descendant cleanup | Built-in `mem` on Windows, native process runner internals and platform job or subreaper |
| `cli/http_worker.tg` | Bounded byte exchange under the native process runner | Platform `http_io` |
| `cli/{windows,linux}/http_io.tg` | Native byte I/O, loopback TCP and worker image discovery | Built-in `mem`, Win32/Winsock and UCRT or glibc |
| `cli/go_profile_capture.tg` | Run Go test and pprof on a native host with process-tree timeouts | Built-in `fs`, `anything`, `anything.process_result`, `go_profile_command`, `json_wire`, `portable_commands`, platform `workflow_host` |
| `cli/go_profile_command.tg` | Rank and report Go CPU samples from a saved raw file | Built-in `fs`, `anything`, `json_wire`, `portable_commands` |
| `cli/profile_commands.tg` | Profile a supplied Python workload and emit a machine-readable ranking | `anything`, `python_profile_json`, `portable_commands`, platform `workflow_host` |
| `cli/library_commands.tg` | Record stable or verify saved library suites | `anything`, `anything.tool_reports`, `library_manifest`, platform `workflow_host` |
| `cli/library_manifest.tg` | Signed integer argument inventories | Built-in `fs`, `tigr_json`, `json_wire`, `anything.library_recording` |
| `cli/case_manifest.tg` | Exact argv and stdin manifest parser | Built-in `fs`, `anything.cli_workflow`, `json_wire`, `tigr_json` |
| `cli/{windows,linux}/workflow_host.tg` | Platform selection for recording, replay, benchmarking and profiling | Platform `anything.cli_*`, `anything.benchmark_*`, `anything.library_*`, `anything.process_*` and `anything.profile_*` |
| `anything/http_response.tg` | `HttpResponseCapture`, HTTP wire decoding and semantic comparison | `.comparison` |
| `anything/tool_reports.tg` | Shared analyzer and saved-recording diff reports | Built-in `fs`, `.comparison`, `.http_response`, `.go_project`, `.library_recording`, `.library_verify`, `.port_plan`, `.python_project`, `.recording`, `.replay`, `.rust_project` |
| `mcp/main.tg` | Native MCP stdio loop | Platform `mcp_stdin`, `session`, `json_wire` |
| `mcp/session.tg` | JSON-RPC lifecycle, tool discovery and dispatch | Built-in `fs`, `tigr_json`, `anything`, `anything.tool_reports`, `json_wire`, `go_tool`, `plan_json`, `python_tool`, `python_profile_json`, `toolkit_version` |
| `mcp/plan_json.tg` | Shared MCP inventory argument parsing | `tigr_json`, `json_wire` |
| `tooling/port_plan_json.tg` | Shared CLI and MCP migration group JSON | `anything`, `json_wire` |
| `mcp/go_tool.tg`, `mcp/python_tool.tg` | Structured Go and Python facts | `anything`, `json_wire`, `port_plan_json` |
| `tooling/toolkit_version.tg` | Shared native CLI and MCP version | None |
| `packaging/build_portable.py` | Portable toolkit archive and checksum manifest | Python standard library, DaoMai, `tigr_json` source and license |
| `tooling/json_wire.tg` | UTF-8 and JSON message framing | `tigr_json` |
| `tooling/python_profile_json.tg` | Shared CLI and MCP profile schema, hotspots and caller measurements | `anything`, `json_wire` |
| `mcp/windows/mcp_stdin.tg`, `mcp/linux/mcp_stdin.tg` | Platform stdin | Windows UCRT or Linux glibc |
| `.codex-plugin/plugin.json`, `.mcp.json` | Codex Skill and MCP launch configuration | `skills/tigr-anything`, native `tigr-anything-mcp` on PATH |
| `anything/rust_project.tg` | Rust inventory and port waves | Built-in `fs`, `.analysis_graph`, `.port_plan`, `.rust_scan` |
| `anything/go_profile.tg` | `GoCpuFunction`, `GoCpuReport`, `decode_go_cpu_profile` | `.go_project` |
| `anything/go_build.tg` | Go target aliases, suffix filters and build expressions | `.go_tag_chars` |
| `anything/go_tag_chars.tg` | Unicode letter and decimal digit ranges for Go tag syntax | None. Generated by `tests/go_build_oracle.go --unicode-table`. |
| `anything/go_scan.tg` | Go lexical package facts and module directive scanner | None |
| `anything/go_project.tg` | Go package inventory, dependency edges and migration waves | Built-in `fs`, `.analysis_graph`, `.go_build`, `.go_scan`, `.port_plan` |
| `anything/rust_scan.tg` | Lexical Rust source facts | None |
| `anything/cases.tg` | `Capture`, `CliCase` | None |
| `anything/comparison.tg` | `Difference`, `first_difference`, `compare_result` | None |
| `anything/project.tg` | `CliPlan`, `plan_cli` | Built-in `fs` |
| `anything/python_project.tg` | `analyze_python_project` | Built-in `fs`, `.analysis_graph`, `.port_plan`, `.python_scan` |
| `anything/python_scan.tg` | Python lexical facts and static import scanner internals | None |
| `anything/analysis_graph.tg` | Directed dependency condensation and wave assignment internals | None |
| `anything/port_plan.tg` | `PortGroup`, `PythonPortPlan`, `PythonUnit`; ranking policy | None |
| `anything/pstats_marshal.tg` | Internal cProfile marshal subset decoder | None |
| `anything/python_pstats.tg` | Profile records, `read_python_pstats`, `decode_python_pstats` | Built-in `fs`, `.pstats_marshal` |
| `anything/python_profile.tg` | `PythonProfileRun`, `PythonHotspot`, `PythonHotspotReport`, `rank_python_profile` | Built-in `fs`, `.port_plan`, `.process_result`, `.python_pstats` |
| `anything/profile_linux.tg` | Native Linux `profile_python` | `.process_linux`, `.process_result`, `.python_profile`, CPython cProfile at runtime |
| `anything/profile_windows.tg` | Native Windows `profile_python` | `.process_windows`, `.process_result`, `.python_profile`, CPython cProfile at runtime |
| `anything/python_bridge.tg` | Bridge specification and Tigr/Python source generator | No generator dependencies. Its output imports the port and `python_bridge_abi`, and uses Python's standard library wrapper. |
| `anything/python_bridge_abi.tg` | Internal fixed-frame UTF-8 error writer for generated exports | Built-in `mem` |
| `anything/recording.tg` | `read_recording`, `write_recording` | Built-in `fs`, `.cases` |
| `anything/replay.tg` | `CaseMismatch`, `compare_suite` | `.cases`, `.comparison` |
| `anything/process_result.tg` | `ProcessResult`, `ProcessUsage`, shared input validation | `.cases` |
| `anything/process_windows.tg` | Windows x64 `run_process` and root CPU time/working-set counters | Built-in `mem`, `kernel32.dll`, `.cases`, `.process_result`, `.process_windows_job` |
| `anything/process_windows_job.tg` | Windows Job Object internals | Built-in `mem`, `kernel32.dll` |
| `anything/process_linux.tg` | glibc Linux x64 `run_process` | Built-in `mem`, `libc.so.6`, `.cases`, `.process_result`, `.process_linux_tree` |
| `anything/process_linux_tree.tg` | Linux subreaper reaping and `wait4` resource accounting | Built-in `mem`, `libc.so.6`, `.cases`, `.process_result` |
| `anything/cli_workflow.tg` | `CliInvocation`, `CliWorkflowResult`, `CliRunFailure` | `.cases`, `.process_result`, `.replay` |
| `anything/cli_windows.tg` | Windows `record_cli`, `replay_cli`, and `replay_cli_cases` | `.cases`, `.cli_workflow`, `.process_windows`, `.process_result`, `.recording` |
| `anything/cli_linux.tg` | Linux `record_cli`, `replay_cli`, and `replay_cli_cases` | `.cases`, `.cli_workflow`, `.process_linux`, `.process_result`, `.recording` |
| `anything/library_call.tg` | TAU1 footer encoding and process observation | `.library_verify`, `.process_result`, `.recording` |
| `anything/library_linux.tg`, `anything/library_windows.tg` | Native harness capture | `.library_call`, `.library_recording`, `.library_verify`, `.process_result`, platform process adapter |
| `anything/library_recording.tg` | TAL1 reference serialization and validated reads | Built-in `fs`, `.library_call`, `.library_verify`, `.process_result`, `.recording` |
| `anything/library_verify.tg` | Signed-integer library cases, result, coverage, mutation and output checks | `.comparison`, `.replay` |
| `anything/benchmark.tg` | CLI command, report, paired elapsed/resource samples, and portable median gates | `.cases`, `.comparison`, `.process_result` |
| `anything/benchmark_windows.tg` | Native Windows `benchmark_cli` and `benchmark_recorded_cli` | Built-in `mem`, `kernel32.dll`, `.benchmark`, `.cli_workflow`, `.process_windows`, `.process_result` |
| `anything/benchmark_linux.tg` | Native Linux `benchmark_cli` and `benchmark_recorded_cli` | `.benchmark`, `.cli_workflow`, `.process_linux`, `.process_linux_tree`, `.process_result` |

The byte comparison has no filesystem or process dependency. The recording module owns the on-disk format. The replay module validates and compares captures from the original and the candidate.
