# Module map

Where each capability and file lives. What the toolkit is, how to install it and the verified targets are in the [README](README.md).
## Layout rules

- `anything/` is the installable core. It never imports `cli/` or `mcp/`.
- `cli/` and `mcp/` are applications over the core. Their `linux/` and `windows/` directories hold bare-named host files selected with `--path`.
- Modules under `anything/wire/`, `anything/analysis/c/`, the Cargo modules in `anything/analysis/rust/` and some `cli/` and `mcp/` modules need `tigr_json` (vendored under `modules/`, recorded in `tigr.modules.lock`). The `from anything import ...` facade does not import them.
- `anything/scan/` needs `tigr_fs` (with `tigr_win32` on Windows) and `tigr_xxhash`, and `tigr_json` for its report. Its `windows/` and `linux/` directories hold the bare `scan_host` module selected with `--path`. The facade does not import it.

- `anything/index/` builds the project graph from the scan inventory and needs the `scan_host` directory. `cli/{linux,windows}/graph_host.tg` runs `tigrgraph`.
- `anything/process/windows/` and `cli/windows/` declare kernel32 imports as `dll="kernel32"`: `tigr_win32` declares the same symbols with other parameter types, and DaoMai rejects two signatures for one library spelling.

## Compiler notes (DaoMai 0.2.71)

Temporary lists that are never freed; check with `--mem-stats` (`live=0`):

- A list literal passed to a function that compares with a chain such as `a <= x <= b`: use `and`.
- A call result passed straight to `fs.write_bytes`: bind it to a local first.
- A list built by a call or literal and passed on to code that reads `args[i]` inside a call argument of `mem.write_i64`: iterate the values instead. `cli/main.tg` and `cli/native.tg` also name the argument list before calling `main`.
- `for x in f():` where `f` returns a new list of objects (`walk`): bind the list first. Lists of strings are freed.
- A list literal argument whose parameter is read inside a `raise` expression or inside the arguments of a call that can raise (`check(ok, " ".join(args))`): build the string in a local first.
- Constructors nested two deep passed straight to a function, `f(B(A([1])))`: bind the outer object first.

## Capabilities

| Capability | Entry point | Source owner |
| --- | --- | --- |
| Project inventory, hashes, image sizes and incremental index | CLI `scan`, `anything.scan.engine.scan_project` | `anything/scan/`, `cli/commands/scan_commands.tg` |
| Project graph and impact queries through `tigrgraph` | CLI `graph` | `anything/index/`, `cli/commands/graph_commands.tg`, `cli/{linux,windows}/graph_host.tg` |
| Functions and types of Tigr, Python, Rust and Go source | CLI `symbols` | `anything/symbols/`, `cli/commands/symbol_commands.tg` |
| Call graph, port cards, port order, status and original-to-port match | CLI `card`, MCP `port_card`, `port_next` | `anything/calls/`, `anything/card/`, `cli/commands/card_commands.tg` |
| Web layout capture, DaoMaiUI generation and layout diff (Windows) | CLI `ui` | `anything/ui/`, `cli/commands/ui_commands.tg`, `cli/*/ui_host.tg` |
| Entry files by kind, project map with Mermaid diagram and "where is X" table | CLI `entries`, `map`; MCP `project_entries`, `project_map` | `anything/entry/`, `anything/map/`, `cli/commands/entry_commands.tg` |
| Android layout/resource port cards with code bindings and coverage (no Compose) | CLI `ui spec --android` | `anything/android/` |
| SQL schema and the code that queries each table | CLI `sql` | `anything/sql/`, `cli/commands/sql_commands.tg` |
| Phased port plan: work packets per function group, target file split, claim/done state | CLI `port-plan`; MCP tools | `anything/portplan/`, `cli/commands/portplan_commands.tg` |
| Links between projects through listen/connect ports and HTTP routes | CLI `workspace`; MCP `workspace_links` | `anything/workspace/`, `cli/commands/workspace_commands.tg` |
| Secret files known by name (`secrets/`, keys, `.env*`): scan lists them and never opens them; every other reader skips them, and one asked for by name is refused | `anything.scan.classify.is_sensitive`, `require_readable` | `anything/scan/classify.tg` |
| Simulation: impact, port dry run, agent schedule, token estimate | CLI `simulate` | `anything/simulate/`, `cli/commands/simulate_commands.tg` |
| Module registry queries and verified Python-to-Tigr port rules | CLI `registry`, `port` | `anything/registry/`, `anything/port/`, `cli/commands/port_commands.tg` |
| Tigr and JavaScript/TypeScript imports, web and cross-language links | CLI `graph build` | `anything/analysis/{tigr,javascript,web,link}/` |
| Rust crate discovery, module references, cycle grouping and port waves | CLI `analyze-rust`, `anything.analyze_rust_project` | `anything/analysis/rust/`, `anything/analysis/graph.tg` |
| Cargo workspace inventory and ranked dependency waves | Native CLI `analyze-rust-workspace` | `cli/commands/cargo_analysis.tg`, `anything/analysis/rust/cargo_*.tg` |
| C and C++ include scan, owner cycles and port starters | Native CLI `analyze-c` | `cli/commands/c_analysis.tg`, `anything/analysis/c/` |
| Go package graph, build constraints and migration waves | CLI `analyze-go`, MCP `analyze_go` | `anything/analysis/go/` |
| Go CPU profile collection and ranking | Native CLI `profile-go`, `rank-go-profile` | `cli/commands/go_profile_*.tg`, `anything/analysis/go/profile.tg` |
| Python import graph and migration ranking | CLI `analyze-python`, MCP `analyze_python` | `anything/analysis/python/` |
| Python profiling and hotspot ranking | Native CLI `profile-python`, MCP `rank_python_profile` | `anything/analysis/python/`, `anything/process/*/profile.tg` |
| Python-to-Tigr bridge for signed integers (source preview) | `anything.generate_python_i64_bridge` | `anything/analysis/python/bridge*.tg` |
| CLI planning from a manifest inventory | `anything.plan_cli` | `anything/plan/project.tg` |
| Record, replay and compare CLI behavior | `record_cli`, `replay_cli`, CLI `record`, `replay`, `diff` | `anything/record/`, `anything/process/*/cli.tg` |
| Gate elapsed time, CPU time and peak memory | Native CLI `gate`, `benchmark_cli` | `anything/bench/`, `anything/process/*/benchmark.tg` |
| Run processes and stop process trees on timeout | `run_process` | `anything/process/` |
| Library-call recording and verification | CLI `record-library`, `verify-library`, `diff-library` | `anything/library/`, `anything/process/*/library.tg`, `cli/commands/library_*.tg` |
| HTTP record, replay, flows, normalization and managed services | Native CLI `record-http`, `replay-http` and `-app` variants | `cli/commands/http_*.tg`, `cli/{linux,windows}/http_*.tg` |
| Compare saved HTTP responses | CLI `diff-http` | `anything/record/http_response.tg`, `anything/plan/reports.tg` |
| MCP tools over stdio | `tigr-anything-mcp` | `mcp/main.tg`, `mcp/session.tg`, `mcp/tools/` |
| Bounded project, graph, symbol and context-packet answers | MCP `project_*`, `graph_*`, `symbol_*`, `context_packet` | `anything/context/`, `mcp/tools/context.tg` |
| Python, Go and Rust unit adapters | `tigr-unit` | `adapters/`, `anything/wire/bridge_codec.tg` |
| Portable toolkit bundle, built from the modules pinned in `tigr.modules.lock` | `packaging/build_portable.tg --modules DIR` (`bundle.tg`), checked by `tests/e2e/portable_toolkit.py` | `packaging/` |

## Tests

| Path | Contents |
| --- | --- |
| `tests/unit/` | Tigr tests, run with `daomai run --path .`; `scan.tg` and `graph_index.tg` also need `--path anything/scan/windows` or `linux`; `graph_commands.tg` is native only, needs a `--path cli/...` directory too and a `tigrgraph` executable |
| `tests/e2e/` | Tigr or Python drivers for built executables, with Python or Go oracles |
| `tests/hosts/{benchmark,process,profile}/{linux,windows}/` | Host files for unit tests, selected with `--path` |
| `tests/fixtures/` | Owned fixtures |

## Source and dependencies

| Module | Purpose | Imports |
| --- | --- | --- |
| `anything/analysis/c/inventory.tg` | Explicit translation-unit inventory for a C or C++ dependency scan. | built-in `fs`, `anything.analysis.c.symbols`, `anything.wire.json_wire`, `tigr_json` |
| `anything/analysis/c/make_dependencies.tg` | Read the single Make dependency rule emitted by GCC -MM. | None |
| `anything/analysis/c/symbols.tg` | GNU nm symbol inventory and conservative object-level provider matching. | None |
| `anything/analysis/c/workspace.tg` | Build C and C++ port groups from compiler-observed header ownership. | `anything.analysis.graph`, `anything.plan.port_plan`, `anything.analysis.c.inventory`, `anything.analysis.c.symbols`, `anything.wire.json_wire`, `anything.wire.port_plan_json` |
| `anything/analysis/go/build.tg` | Select Go source files for an explicit target and build-tag set. | `anything.analysis.go.tag_chars` |
| `anything/analysis/go/profile.tg` | Read sampled CPU stacks from Go pprof and attribute them to a migration plan. | `anything.analysis.go.project` |
| `anything/analysis/go/project.tg` | Build the package graph and migration waves for one listed Go module. | built-in `fs`, `anything.analysis.graph`, `anything.analysis.go.build`, `anything.analysis.go.scan`, `anything.plan.port_plan` |
| `anything/analysis/go/scan.tg` | Read package declarations and import specs from Go source without executing it. | None |
| `anything/analysis/go/tag_chars.tg` | Unicode letter and decimal digit ranges for Go tag syntax; generated by `tests/e2e/go_build_oracle.go --unicode-table`. | None |
| `anything/analysis/graph.tg` | Condense a directed dependency graph and compute dependency-first waves. | None |
| `anything/analysis/python/bridge.tg` | Generate Python bindings and native Tigr scaffolding for explicit i64 signatures. | built-in `ctypes`, built-in `functools`, built-in `inspect`, built-in `sys`, built-in `threading`, `pathlib` |
| `anything/analysis/python/bridge_abi.tg` | Internal buffer writer for generated, native Python bridge exports. | built-in `mem` |
| `anything/analysis/python/profile.tg` | Join measured Python functions to a static migration plan. | `anything.plan.port_plan`, `anything.process.core.result`, `anything.analysis.python.pstats`, built-in `fs`, built-in `cProfile`, built-in `os`, built-in `runpy`, built-in `sys` |
| `anything/analysis/python/project.tg` | Resolve Python project imports without loading its code, then plan native ports. | built-in `fs`, `anything.analysis.graph`, `anything.plan.port_plan`, `anything.analysis.python.scan` |
| `anything/analysis/python/pstats.tg` | Portable readers for CPython cProfile recordings. | built-in `fs`, `anything.analysis.python.pstats_marshal` |
| `anything/analysis/python/pstats_marshal.tg` | Read the bounded subset of CPython marshal used by cProfile stats. | None |
| `anything/analysis/python/scan.tg` | Lexical Python facts for migration planning. The scanner never executes source. | None |
| `anything/analysis/rust/cargo_resolution.tg` | Selected feature and dependency facts from Cargo format 1 resolution. | `anything.wire.json_wire`, `tigr_json` |
| `anything/analysis/rust/cargo_workspace.tg` | Cargo workspace source inventory and dependency-first migration ranking. | `anything.analysis.graph`, `anything.plan.port_plan`, `anything.analysis.rust.project`, `anything.analysis.rust.cargo_resolution`, `anything.wire.json_wire`, `tigr_json` |
| `anything/analysis/rust/cargo_workspace_json.tg` | Machine-readable package, target and migration group reports. | `anything.analysis.rust.cargo_resolution`, `anything.analysis.rust.cargo_workspace`, `anything.wire.json_wire`, `anything.wire.port_plan_json` |
| `anything/analysis/rust/project.tg` | Discover conventional Rust crate modules and plan a dependency-first port. | built-in `fs`, `anything.analysis.graph`, `anything.plan.port_plan`, `anything.analysis.rust.scan` |
| `anything/analysis/rust/scan.tg` | Conservative lexical facts for file-backed Rust modules. | None |
| `anything/bench/benchmark.tg` | Behavior-checked elapsed-time comparison for native executable workloads. | `anything.record.cases`, `anything.record.comparison`, `anything.process.core.result` |
| `anything/index/build.tg` | Nodes and `CONTAINS` edges from a scan inventory. | `anything.scan.model`, `anything.index.model`, `anything.index.imports` |
| `anything/index/imports.tg` | `IMPORTS` edges from the Go, Python and Rust analyzers. | built-in `fs`, `anything.analysis.*`, `anything.plan.port_plan`, `anything.index.model` |
| `anything/index/jsonl.tg` | `tigrgraph` JSON Lines and the build report. | `anything.index.*`, `anything.wire.json_wire` |
| `anything/index/store.tg` | `graph.jsonl` written in blocks, replaced at once. | `scan_host`, `anything.index.jsonl`, `anything.wire.json_wire` |
| `anything/index/model.tg` | Graph records and coverage. | None |
| `anything/index/links.tg` | Endpoint nodes and cross-language edges. | `anything.analysis.link`, `anything.index.model` |
| `anything/index/lang_imports.tg` | Dart, Java, Kotlin, C#, C and C++ `IMPORTS` edges; secret files are never read. | built-in `fs`, `scan_host`, `anything.analysis.{clike,jvm,csharp,dart,cpp}`, `anything.index.model` |
| `anything/index/script_imports.tg` | Tigr and JavaScript/TypeScript `IMPORTS` edges. | built-in `fs`, `anything.analysis.{tigr,javascript}`, `anything.index.model` |
| `anything/analysis/{tigr,javascript}/` | Import scanners and loader-like resolution. | See source |
| `anything/analysis/{web,link}/` | HTML and CSS references, HTTP and WebSocket routes, JNI and embedded assets. | See source |
| `anything/symbols/` | Lexer and symbol extraction; `engine` needs `scan_host`. | See source |
| `anything/context/` | Bounded scan, symbol, graph and context-packet answers; needs `scan_host`, `graph_host` and `tigr_json`. | `anything.{scan,index,symbols}`, `anything.wire.json_wire` |
| `anything/library/call.tg` | Separate unit-call metadata from the byte streams observed by a process runner. | `anything.library.verify`, `anything.process.core.result`, `anything.record.recording` |
| `anything/library/recording.tg` | Versioned reference suites for signed-integer library calls. | built-in `fs`, `anything.library.call`, `anything.library.verify`, `anything.process.core.result`, `anything.record.recording` |
| `anything/library/verify.tg` | Compare observed signed-integer calls at a library API boundary. | `anything.record.comparison`, `anything.record.replay` |
| `anything/plan/port_plan.tg` | Public records and ranking for a Python migration plan. | None |
| `anything/plan/project.tg` | Inventory common project manifests and plan a CLI port. | built-in `fs` |
| `anything/plan/reports.tg` | Shared actions for the command-line and MCP front ends. | built-in `fs`, `anything.record.comparison`, `anything.record.http_response`, `anything.analysis.go.project`, `anything.library.recording`, `anything.library.verify`, `anything.plan.port_plan`, `anything.analysis.python.project`, `anything.record.recording`, `anything.record.replay`, `anything.analysis.rust.project` |
| `anything/process/core/result.tg` | Shared result and validation for the native runners. | `anything.record.cases` |
| `anything/process/linux/benchmark.tg` | Behavior-checked CLI timing on native Linux x64. | `anything.bench.benchmark`, `anything.record.cases`, `anything.record.workflow`, `anything.process.linux.process`, `anything.process.linux.tree`, `anything.process.core.result` |
| `anything/process/linux/cli.tg` | Record and replay complete CLI suites on native Linux x64. | `anything.record.cases`, `anything.record.workflow`, `anything.process.linux.process`, `anything.process.core.result`, `anything.record.recording` |
| `anything/process/linux/library.tg` | Capture one native Linux library harness invocation. | `anything.library.call`, `anything.library.verify`, `anything.process.linux.process`, `anything.process.core.result` |
| `anything/process/linux/process.tg` | Direct process capture for native glibc Linux x64. | built-in `mem`, `anything.record.cases`, `anything.process.core.result`, `anything.process.linux.tree` |
| `anything/process/linux/profile.tg` | Run a CPython workload under cProfile on native glibc Linux x64. | `anything.process.linux.process`, `anything.process.core.result`, `anything.analysis.python.profile` |
| `anything/process/linux/tree.tg` | Descendant reaping for a dedicated Linux supervisor process. | built-in `mem`, `anything.record.cases`, `anything.process.core.result` |
| `anything/process/windows/benchmark.tg` | Behavior-checked CLI timing on native Windows x64. | built-in `mem`, `anything.bench.benchmark`, `anything.record.cases`, `anything.record.workflow`, `anything.process.windows.process`, `anything.process.core.result` |
| `anything/process/windows/cli.tg` | Record and replay complete CLI suites on native Windows x64. | `anything.record.cases`, `anything.record.workflow`, `anything.process.windows.process`, `anything.process.core.result`, `anything.record.recording` |
| `anything/process/windows/job.tg` | Win64 Job Object membership and deadline management. | built-in `mem` |
| `anything/process/windows/library.tg` | Capture one native Windows library harness invocation. | `anything.library.call`, `anything.library.verify`, `anything.process.windows.process`, `anything.process.core.result` |
| `anything/process/windows/process.tg` | Direct process capture for native Windows x64. | built-in `mem`, `anything.record.cases`, `anything.process.core.result`, `anything.process.windows.job` |
| `anything/process/windows/profile.tg` | Run a CPython workload under cProfile on native Windows x64. | `anything.process.windows.process`, `anything.process.core.result`, `anything.analysis.python.profile` |
| `anything/record/cases.tg` | Inputs and captured results for a batch of CLI cases. | None |
| `anything/record/comparison.tg` | Compare recorded program behavior at a porting boundary. | None |
| `anything/record/http_response.tg` | Read and compare complete captured HTTP/1.x responses. | `anything.record.comparison` |
| `anything/record/recording.tg` | Versioned byte encoding and filesystem I/O for CLI recordings. | built-in `fs`, `anything.record.cases` |
| `anything/record/replay.tg` | Compare completed CLI invocations against a recorded suite. | `anything.record.cases`, `anything.record.comparison` |
| `anything/record/workflow.tg` | Shared case inputs, results, and comparison for native CLI workflows. | `anything.record.cases`, `anything.process.core.result`, `anything.record.replay` |
| `anything/scan/classify.tg` | Language, kind and support rules from names, paths and leading bytes. | None |
| `anything/scan/engine.tg` | Walk a project, hash changed files and maintain the incremental index. | `scan_host`, `xxhash`, `anything.scan.model`, `anything.scan.classify`, `anything.scan.image`, `anything.scan.index` |
| `anything/scan/image.tg` | Pixel sizes from image headers. | None |
| `anything/scan/index.tg` | Encode and decode the checksummed scan index. | `xxhash`, `anything.scan.model`, `anything.wire.json_wire` |
| `anything/scan/model.tg` | Public inventory records. | None |
| `anything/scan/report.tg` | The `tigr-anything/scan@1` JSON report. | `anything.scan.model`, `anything.wire.json_wire` |
| `anything/scan/windows/scan_host.tg`, `anything/scan/linux/scan_host.tg` | File access of one platform for the engine. | `tigrfs.types`, `tigrfs_windows` or `tigrfs_linux` |
| `anything/wire/bridge_codec.tg` | ASCII JSON values and byte buffers shared by generated unit bridges. | built-in `mem`, `tigr_json` |
| `anything/wire/json_wire.tg` | UTF-8 framing and JSON strings used by native tooling. | `tigr_json` |
| `anything/wire/port_plan_json.tg` | Shared JSON output for port plans. | `anything`, `anything.wire.json_wire` |
| `anything/wire/python_profile_json.tg` | Shared JSON encoding for CLI and MCP Python profile reports. | `anything`, `anything.wire.json_wire` |
| `anything/wire/toolkit_version.tg` | Version shared by native toolkit entry points. | None |
| `cli/commands/c_analysis.tg` | Collect compiler dependencies and object symbols without building the project. | `anything.process.core.result`, `anything.analysis.c.inventory`, `anything.analysis.c.symbols`, `anything.analysis.c.workspace`, `anything.wire.json_wire`, `anything.analysis.c.make_dependencies`, `workflow_host` |
| `cli/commands/cargo_analysis.tg` | Run offline Cargo metadata under the native process deadline. | built-in `fs`, `anything.process.core.result`, `anything.analysis.rust.cargo_resolution`, `anything.analysis.rust.cargo_workspace`, `anything.analysis.rust.cargo_workspace_json`, `anything.wire.json_wire`, `workflow_host` |
| `cli/commands/case_manifest.tg` | Read exact argv and stdin bytes from a JSON case manifest. | built-in `fs`, `anything.record.workflow`, `anything.wire.json_wire`, `tigr_json` |
| `cli/commands/go_profile_capture.tg` | Collect a Go test or benchmark CPU profile and rank its sampled frames. | built-in `fs`, `anything`, `anything.process.core.result`, `cli.commands.go_profile_command`, `anything.wire.json_wire`, `cli.commands.portable_commands`, `workflow_host` |
| `cli/commands/go_profile_command.tg` | Rank a saved Go CPU profile using the native migration CLI. | built-in `fs`, `anything`, `anything.wire.json_wire`, `cli.commands.portable_commands` |
| `cli/commands/graph_commands.tg` | Build the graph and forward queries to `tigrgraph`. | `anything.index.*`, `anything.scan.*`, `anything.wire.json_wire`, `graph_host`, `scan_host`, `tigr_json` |
| `cli/commands/http_case_manifest.tg` | Validate HTTP case manifests and construct literal requests. | built-in `fs`, `anything.record.workflow`, `cli.commands.case_manifest`, `anything.wire.json_wire`, `tigr_json` |
| `cli/commands/http_commands.tg` | Record stable HTTP cases and replay their saved wire requests. | built-in `fs`, `anything`, `anything.record.workflow`, `anything.process.core.result`, `anything.record.recording`, `cli.commands.http_case_manifest`, `http_io`, `cli.commands.http_flow`, `cli.commands.http_normalization`, `cli.commands.http_seed`, `workflow_host`, `http_service` |
| `cli/commands/http_flow.tg` | Validate sequential HTTP bindings and resolve them within one sweep. | `anything`, `anything.record.workflow`, `cli.commands.http_flow_json`, `anything.wire.json_wire`, `tigr_json` |
| `cli/commands/http_flow_json.tg` | Resolve JSON response pointers and project validated binding fields. | `anything.wire.json_wire`, `tigr_json` |
| `cli/commands/http_json.tg` | Compare structured JSON bodies while preserving raw HTTP observations. | `anything.wire.json_wire`, `tigr_json` |
| `cli/commands/http_normalization.tg` | Apply a saved HTTP comparison policy to decoded response fields. | `anything`, `cli.commands.http_json`, `anything.wire.json_wire` |
| `cli/commands/http_seed.tg` | Snapshot named seed files before running any managed HTTP service. | built-in `fs`, `http_workspace_io`, `anything.wire.json_wire`, `tigr_json` |
| `cli/commands/http_worker.tg` | One loopback HTTP byte exchange in the timeout-controlled worker. | `http_io` |
| `cli/commands/library_commands.tg` | Native recording and verification for signed-integer harness suites. | `anything`, `anything.plan.reports`, `cli.commands.library_manifest`, `workflow_host` |
| `cli/commands/library_manifest.tg` | Read named vectors of signed integer arguments from JSON. | built-in `fs`, `anything.library.recording`, `anything.wire.json_wire`, `tigr_json` |
| `cli/commands/portable_commands.tg` | Native entry point for inspecting and verifying Tigr ports. | `anything`, `anything.plan.reports` |
| `cli/commands/scan_commands.tg` | Parse the `scan` flags and print the inventory report. | `anything.scan.engine`, `anything.scan.model`, `anything.scan.report`, `scan_host` |
| `cli/commands/profile_commands.tg` | Run and report a Python source workload through the native migration CLI. | `anything`, `anything.wire.python_profile_json`, `cli.commands.portable_commands`, `workflow_host` |
| `cli/linux/graph_host.tg`, `cli/windows/graph_host.tg` | Run `tigrgraph` and read `TIGRGRAPH`. | `anything.process.*`, built-in `mem` (Linux), `win32.process` (Windows) |
| `cli/linux/http_io.tg` | glibc byte I/O and executable discovery for the local HTTP worker. | built-in `mem` |
| `cli/linux/http_service.tg` | Linux service lifetime in the native CLI's dedicated subreaper. | built-in `mem`, `anything.process.linux.process`, `anything.process.linux.tree` |
| `cli/linux/http_workspace_io.tg` | Linux path resolution and exclusive seed-file transfer. | built-in `mem`, `anything.process.linux.process`, `anything.wire.json_wire` |
| `cli/linux/workflow_host.tg` | Native Linux actions for the port workflow. | `anything.process.linux.benchmark`, `anything.process.linux.cli`, `anything.process.linux.library`, `anything.process.linux.process`, `anything.process.linux.profile` |
| `cli/main.tg` | Portable entry point for read-only migration commands. | built-in `sys`, `cli.commands.portable_commands`, `cli.commands.scan_commands`, `cli.commands.graph_commands` |
| `cli/native.tg` | Native entry point for recording, replaying and gating CLI ports. | built-in `fs`, built-in `sys`, `anything`, `cli.commands.c_analysis`, `cli.commands.case_manifest`, `cli.commands.cargo_analysis`, `cli.commands.library_commands`, `cli.commands.portable_commands`, `workflow_host`, `anything.wire.toolkit_version`, `cli.commands.profile_commands`, `cli.commands.go_profile_command`, `cli.commands.go_profile_capture`, `cli.commands.http_case_manifest`, `cli.commands.http_seed`, `cli.commands.http_commands`, `cli.commands.http_worker`, `cli.commands.scan_commands`, `cli.commands.graph_commands` |
| `cli/windows/http_io.tg` | Windows byte I/O and executable discovery for the local HTTP worker. | built-in `mem` |
| `cli/windows/http_service.tg` | Windows service lifetime under a private Job Object. | built-in `mem`, `anything.process.windows.process`, `anything.process.windows.job` |
| `cli/windows/http_workspace_io.tg` | Windows path resolution and exclusive seed-file transfer. | built-in `mem`, `anything.process.windows.process`, `http_io` |
| `cli/windows/workflow_host.tg` | Native Windows actions for the port workflow. | `anything.process.windows.benchmark`, `anything.process.windows.cli`, `anything.process.windows.library`, `anything.process.windows.process`, `anything.process.windows.profile` |
| `mcp/linux/mcp_stdin.tg` | Native glibc standard input for the MCP transport. | None |
| `mcp/main.tg` | Read newline-delimited MCP requests from standard input. | `mcp_stdin`, `mcp.session`, `anything.wire.json_wire` |
| `mcp/session.tg` | JSON-RPC lifecycle and MCP tool dispatch. | built-in `fs`, `tigr_json`, `anything`, `anything.plan.reports`, `anything.wire.json_wire`, `anything.wire.toolkit_version`, `mcp.tools.go`, `mcp.tools.plan`, `mcp.tools.python`, `anything.wire.python_profile_json`, `mcp.tools.context` |
| `mcp/tools/context.tg` | Schemas and argument checks of the project, graph and symbol tools. | `anything.context`, `anything.symbols`, `mcp.tools.plan`, `tigr_json` |
| `mcp/tools/go.tg` | Encode Go package graphs for MCP. | `anything`, `anything.wire.json_wire`, `anything.wire.port_plan_json` |
| `mcp/tools/plan.tg` | Shared inventory input for structured MCP port plans. | `tigr_json`, `anything.wire.json_wire` |
| `mcp/tools/python.tg` | Encode Python-specific facts for MCP. | `anything`, `anything.wire.json_wire`, `anything.wire.port_plan_json` |
| `mcp/windows/mcp_stdin.tg` | Native Windows standard input for the MCP transport. | None |
