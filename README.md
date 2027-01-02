# tigr-anything

`tigr-anything` is an AI agent toolkit for porting libraries and applications from other languages to standalone Tigr. It brings together an agent Skill, a native CLI, a native MCP server, and a Codex plugin. The CLI and MCP server share a core written in Tigr.

The deliverable is a standalone Tigr library or application. The agent analyzes the original, records representative behavior, and writes the port in Tigr. The toolkit replays the cases against the candidate, compares the observations, and measures performance where a gate is available. Final verification exercises the direct Tigr import or executable with the original implementation and its runtime absent. For a closed-source original, find a license-compatible open-source implementation of the same feature and verify its behavior before using it as a source for the port.

CLI verification accepts reference executables written in Rust, Python, C, Go, JavaScript, and other languages. Source analysis and profiling adapters support specific languages. The Python profiler measures the original workload using CPython and reads the resulting profile in Tigr.

## Source layout

| Path | Contents |
| --- | --- |
| `anything/` | The core, installed with `daomai install tigr-anything` and used as `import anything`. It never imports `cli/` or `mcp/`. |
| `anything/record/` | CLI cases, captures, snapshots, replay and comparison. |
| `anything/plan/` | Port plans, CLI project plans and the reports built from them. |
| `anything/analysis/` | Source analysis: `rust/` (crates and Cargo workspaces), `go/`, `python/` and `c/`, with the shared dependency graph in `graph.tg`. |
| `anything/library/` | Signed-integer library-call recordings and verification. |
| `anything/process/` | Process execution and measurement: `core/` shared results, `linux/` and `windows/` host adapters. |
| `anything/bench/` | CLI benchmark measurement and gates. |
| `anything/wire/` | JSON wire helpers, report encoders and the bridge codec. These modules use `tigr_json`. |
| `cli/` | `main.tg` portable CLI, `native.tg` full CLI, `commands/` command modules, `linux/` and `windows/` host files chosen with `--path`. |
| `mcp/` | `main.tg` stdio loop, `session.tg`, `tools/` and the `linux/` and `windows/` stdin readers. |
| `adapters/`, `examples/`, `catalog/`, `packaging/` | Go, Rust and Python unit adapters, an example, the module catalog tools and the portable bundle builders. |
| `skills/` | Agent skills. |
| `tests/unit/` | Tigr tests run with `daomai run --path .`. |
| `tests/e2e/` | Tigr or Python drivers that run built executables, with Python or Go oracles. |
| `tests/hosts/` | Platform host files for the unit tests, chosen with `--path`. |
| `tests/fixtures/` | Owned fixtures. |

Deep imports moved from `anything.<file>` to this tree, for example `anything.process_windows` is now `anything.process.windows.process` and `anything.tool_reports` is `anything.plan.reports`. `from anything import ...` is unchanged. The published v0.1.x packages still use the old flat names (`anything.process_windows`, `anything.cli_linux`, ...); the names in this README are those of this checkout.

## Toolkit components

| Component | What it provides in this checkout |
| --- | --- |
| Agent Skill | Instructions for planning, implementing and verifying a standalone Tigr port. See [the Skill](skills/tigr-anything/SKILL.md) and the [Web → DaoMaiUI guide](skills/framework-to-daomaiui/references/web-to-daomaiui.md). |
| TigrMCP_AI Skill | How AI chats on one project coordinate through the TigrMCP_AI MCP server: claims, questions, standby and tasks. See [the Skill](skills/TigrMCP_AI/SKILL.md). |
| Native CLI | Source analysis for Rust crates and Cargo workspaces, Go and Python, C and C++ include graphs, Python workload profiling, Go CPU profile collection and ranking, HTTP recording and replay with optional service launch, saved HTTP response comparison, CLI recording and replay, library suite verification, saved-recording comparison and CLI performance gates. See [the native workflow](#record-replay-and-gate-a-cli-port). |
| Native MCP server | Stdio tools for compiler capability discovery, Rust, Go and Python source analysis, saved Python profile ranking, and comparison of saved CLI or library recordings. See [the tool list](#run-the-mcp-server-and-local-plugin). |
| Codex plugin | Agent integration that registers the Skill and configures MCP. A portable toolkit ZIP also bundles the native CLI for direct use. See [the local plugin manifest](.codex-plugin/plugin.json). |
| Shared Tigr core | The reusable API behind the tools. Tigr consumers install the published core with `daomai install tigr-anything` and use `import anything`. See [the core API](#api-reference). |

### Portable toolkit ZIP

A toolkit ZIP contains the full native CLI, native MCP server, Skill and local Codex plugin manifest. Extract it and run `bin/tigr-anything --version` or `bin/tigr-anything --help`. On Windows use `.exe`. Run either executable by absolute path from your project directory. The plugin's packaged configuration resolves its server relative to the plugin root. The Windows and glibc Linux packages are built separately.

To build a local bundle, run the packager on the target x64 host with the native DaoMai executable and a `modules` directory holding `tigr_json`, `tigr_fs`, `tigr_win32` and `tigr_xxhash` at the versions in `tigr.modules.lock` (`daomai install tigr_json-0.4.5` and so on, on either host). The generated CLI and MCP executable run without Python or DaoMai. Use `--runtime` when the DaoMai installation needs an explicit native runtime search directory.

```sh
# On Windows use --path packaging/windows.
daomai run --path packaging/linux packaging/build_portable.tg -- --version 0.3.0 --daomai /path/to/daomai \
  --modules modules --output /path/to/scratch/artifacts
```

The command prints the ZIP SHA-256. The archive also contains `bundle.json` with the host target, compiler version, module versions and digests, and file digests; module licenses are under `licenses/`. This toolkit archive is separate from the core source ZIP used by `daomai install tigr-anything`.

### Build the portable analysis CLI from source

Build the CLI from the repository root with DaoMai. The [`scan`](#inventory-a-project) command needs `tigr_json`, `tigr_fs` and `tigr_xxhash` in `modules/` and a host directory. On Windows replace `linux` with `windows` in both `--path` values and choose `-o tigr-anything.exe`.

```sh
daomai install tigr_json
daomai install tigr_fs
daomai install tigr_xxhash
daomai build cli/main.tg --path . --path anything/scan/linux --path cli/linux --release -o tigr-anything
./tigr-anything analyze-rust ./tests/fixtures/rust_analysis
./tigr-anything diff reference.tac candidate.tac
```

The analyzer selects `src/lib.rs` before `src/main.rs`. Pass an explicit relative entry after the project root for a different Cargo target. It scans one crate without running Cargo and groups conventional `mod` files and explicit `crate::`, `self::`, and `super::` references by dependency wave. Starts are ready groups with visible symbols and no prerequisite groups. It reports `unsafe`/FFI as blocked and flags constructs requiring review, such as conditional compilation, alternate paths, and macros. This is a lexical estimate for at most 256 UTF-8 source files of up to 65,536 characters each. Confirm Cargo targets, workspace dependencies, generated code, and re-exports with the original build.

The CLI returns 0 for a successful analysis or matching recordings, 1 for a behavior mismatch, and 2 for invalid input or usage. These CLI commands are also available through `daomai run --path . --path anything/scan/windows --path cli/windows cli/main.tg -- …` (the `linux` directories with `--native` on Linux). `graph` needs a built executable.

### Inventory a project

`scan` lists every file of a project without running anything and without AI.

```sh
./tigr-anything scan /workspace/project
./tigr-anything scan /workspace/project --state /scratch/scan-state --limit 200
./tigr-anything scan /workspace/project --state /scratch/scan-state --verify
```

The `tigr-anything/scan@1` JSON summary counts files and bytes by kind (`source`, `config`, `build`, `asset`, `binary`, `generated`, `vendor`, `build-output`, `test`, `fixture`), language and analysis support (`supported` for languages with an analyzer here, `partial` for manifests a command only reads, else `unsupported`). Unrecognized files are listed with language `unsupported`. `--offset` and `--limit` (default 100, at most 1000) add a page of files with relative path, size, XXH64, language, kind, support and, for images, the pixel size read from the PNG, JPEG, GIF, BMP, WebP, ICO or SVG header or the reason it could not be read. TIFF and AVIF sizes are not read.

`.git`, `.hg` and `.svn` are skipped, and links and junctions are never followed. Vendor and build output files are counted and listed but not read; ambiguous names such as `build` or `target` count as output only beside a build file. `--max-files` (100000), `--max-file-bytes` (64 MiB) and `--max-depth` (64) report what they leave out. Nothing is written unless `--state DIR` is given. The index in that directory lets the next scan hash only files whose size or modification time changed, and report added, changed, removed and unchanged files. `--verify` hashes everything again. A damaged index is reported and rebuilt.

Tigr programs call `anything.scan.engine.scan_project(root, options)` and receive a `ScanInventory`, with `--path anything/scan/windows` or `anything/scan/linux`. The Linux host has not been run.

### Build a project graph

`graph` turns the inventory into a graph and hands it to [TigrGraph](https://github.com/conkiubebong/TigrGraph) 0.1.x or 0.2.x, a separate executable. Give its path with `--tigrgraph PATH` or the `TIGRGRAPH` environment variable.

```sh
./tigr-anything graph build /workspace/project --state /scratch/graph --tigrgraph /opt/tigrgraph
./tigr-anything graph impact --state /scratch/graph file:src/util.py
./tigr-anything graph query find --state /scratch/graph --name util
```

`build` writes the scan index, `graph.jsonl` and `graph.db` into `--state` and nothing else; `graph.db` is replaced. It prints `tigr-anything/graph-build@1`. `node`, `neighbors`, `find`, `path`, `impact`, `sccs`, `stats` and `export` (optionally after `query`) pass their arguments to `tigrgraph` with `--db`, and return its output and exit status. Another `tigrgraph` version or answer schema is refused with exit 2.

Symbol records retain the parser's 1-based declaration `line` in JSONL and the
database, alongside the relative source path. A zero/unknown line is omitted;
it is never guessed from the symbol name. These anchors locate static source
evidence and do not establish runtime execution or branch conditions.

| Node key | Kind | Meaning |
| --- | --- | --- |
| `workspace` | `workspace` | the project root; `CONTAINS` every file |
| `file:<path>` | `file`, or `asset` for assets and binaries | `status` holds the scan kind, `hash` the XXH64 |
| `package:<dir>` | `package` | a Go package (`.` for the root); `CONTAINS` its non-test files |

`IMPORTS` edges:

| Language | Edge | Provenance |
| --- | --- | --- |
| Go | file to package, for import paths under the nearest `go.mod` module | `static` (`inferred` from a test to its own package) |
| Python | file to file, resolved from the project root; test files only as importers | `inferred` |
| Rust | file to file, for crates with `src/lib.rs` or `src/main.rs` | `inferred` |
| Tigr | file to file, following the module loader; several candidates (host files chosen with `--path`) give one edge each | `static`, or `inferred` when ambiguous |
| JavaScript, TypeScript | relative specifiers and `tsconfig` aliases, including CSS and assets; `package.json` `exports` and bundler aliases are not read | `static`, or `inferred` when ambiguous |

Cross-language edges:

| Edge | Meaning |
| --- | --- |
| `CALLS_API`, `USES_PROTOCOL` | `fetch` or WebSocket use in JavaScript and TypeScript to an `endpoint` node |
| `SERVED_BY` | `endpoint` to the file that declares the Rust or Go route (not the handler file) |
| `USES_ASSET` | HTML and CSS references, embedded resources, and CSS class use (guessed by name) |
| `BINDS_FFI` | JNI from Java `native` and Kotlin `external` declarations to C, C++, Rust or cgo, one edge per pair of files; `ffiBound` of `ffiDeclarations` in the report counts the declarations |

No edge is ever `verified`. C, C++ and other languages have no import edges; the report names them in `noImportEdges` and lists what stayed unresolved. A missing edge therefore does not prove that a change is safe. Vendor files are listed but not analyzed, and build output is only counted. The Rust analyzer limits (256 files, 65,536 characters each) apply per crate, and Python packages under a `src/` layout stay unresolved.

### List functions and types

```sh
./tigr-anything symbols list /workspace/project --name parse --limit 20
./tigr-anything symbols context /workspace/project 'src/util.py::parse' --max-bytes 8192
```

`symbols` reads functions, methods and types from Tigr, Python, Rust and Go source without running it, and prints `tigr-anything/symbols@1` JSON. `context` returns one symbol's source with the file's imports. The analysis is lexical: it does not expand macros, evaluate `cfg`, or report callers and callees. A repeated name gets a `#2` suffix, so that ID changes if an earlier duplicate is added. Files above 4 MB are not read.

### Port cards

`card plan|show|status|mark|match|callers|callees|calls|measure` orders functions from the leaves up and gives a small card for each one: signature, visible reads and writes, errors and callees, then source on demand. `match ORIGINAL PORT` pairs original symbols with Tigr symbols; a name match is only a candidate. A card becomes `verified` only when two recordings match, and a source change cancels it. Calls are found from the text: functions passed as values, macros and dynamic calls have no edge, and unresolved calls are listed. In Java, Kotlin, C# and C++, `new Foo()` (and `Foo()` where `new` is not written) reaches the constructor or type of another file that the caller imports or includes; a project type the file does not see stays unresolved. `graph build` adds the `CALLS` edges.

### Simulate and apply port rules

`simulate impact|port|agents|tokens` works on a built graph and reports `tigr-anything/simulate@1`. Every answer is marked as a simulation or an estimate: durations are declared weights and a token is counted as four bytes.

`registry find|show|api|deps|rules` queries the module catalog (pass `--catalog FILE` in an installed bundle). `port plan|dry-run|apply` translates a small subset of pure Python functions (integers, booleans, strings, lists) with fixed rules and writes to a new directory. A rule counts as verified only for the fixtures that compared it with CPython. Integers are 64-bit and overflow or an index out of range stops the program instead of raising. Dictionaries, floats, classes and comprehensions are reported as unresolved.

### Plan a Cargo workspace port

Run the full native CLI with the absolute paths to Cargo and the workspace manifest. On Windows use the `.exe` binaries and Windows paths.

```sh
./tigr-anything analyze-rust-workspace /absolute/path/to/cargo /workspace/Cargo.toml 30000
```

The command uses `cargo metadata --offline --no-deps --format-version 1` under a process-tree deadline. It reports Cargo workspace members, default members, declared targets, dependency aliases, optional and target-specific edges, and native link declarations. It reads the selected library and binary source trees using the Rust crate analyzer. It does not build packages or execute build scripts.

The JSON report uses schema `tigr-anything/cargo-workspace@1`. Inspect `packages` for Cargo declarations and source findings, `groups` for dependency-first waves and blockers, and `startHere` for ready groups with visible symbols reachable from the default members. Without a target, waves cover unconditional, non-optional normal dependencies between workspace members.

Supply `--target TRIPLE` for a resolved graph. Use `--features LIST` with comma-separated names, optionally `--no-default-features`, or use `--all-features`.

```sh
./tigr-anything analyze-rust-workspace /absolute/path/to/cargo /workspace/Cargo.toml 30000 \
  --target x86_64-unknown-linux-gnu --features app/tools --no-default-features
```

Resolved mode uses `cargo metadata --locked --offline --filter-platform`. Keep a current `Cargo.lock` and cache the dependencies needed for offline Cargo resolution. The report includes Cargo's enabled features and resolved edge kinds. Waves use the enabled normal edges between workspace members, including selected optional and target-specific edges. Build and development edges are listed separately. The source inventory skips targets whose required features are absent from the metadata. Source scanning remains lexical, so review per-compilation feature differences, `cfg` branches, generated code and macros with the original build. [Cargo metadata documentation](https://doc.rust-lang.org/cargo/commands/cargo-metadata.html)

The analyzer accepts up to 256 packages and applies the crate scan limits to each selected target. Verified with Cargo 1.100 on Windows x64 and Cargo 1.85.1 on Debian WSL x64.

### Plan a C or C++ port from compiler includes

Use the native CLI with an absolute path to a compatible GCC executable, the project root, and the JSON inventory. The timeout is per translation unit.

```sh
./tigr-anything analyze-c /usr/bin/gcc /absolute/project /absolute/inventory.json 5000
```

```json
{
  "includeDirs": ["include"],
  "units": [
    {"path": "src/core.c", "headers": ["include/core.h"], "standard": "c11"},
    {"path": "src/main.cpp", "defines": ["WITH_LOGGING=1"], "standard": "c++17"}
  ]
}
```

List up to 256 translation units using project-relative paths. `headers` assigns each interface header to one source unit. `includeDirs` gives the shared include search order. `defines` supplies per-unit object-like macro definitions, and `standard` optionally selects the compiler language standard. The command runs `gcc -MM` for the chosen configuration and reports preprocessor-observed user headers without building or linking objects. [GCC preprocessing options](https://gcc.gnu.org/onlinedocs/gcc/Preprocessor-Options.html)

The JSON report uses `tigr-anything/c-workspace@1`. It groups cycles and orders units by dependencies inferred from the included headers and their declared owners. `startHere` ranks groups with declared interfaces and no known prerequisite or flagged include. Review unassigned headers, out-of-project includes, and build settings when choosing the port boundary. The report covers one preprocessor configuration and does not infer symbol-level linkage, exported signatures, C++ templates or ABI equivalence. Verified on Windows x64 with MinGW GCC 16.2 and Debian WSL x64 with GCC 14.2.

### Plan a Go port with the CLI

```sh
./tigr-anything analyze-go tests/fixtures/go_project internal/calc/calc.go internal/calc/calc_test.go
```

Supply one module root containing `go.mod` and 1 to 256 project-relative files. Add `--target GOOS GOARCH` before the filenames to select files by suffix and by modern `//go:build` or legacy `// +build` constraints. Repeat `--tag NAME` for user or toolchain tags. The selector derives OS, architecture and Unix tags from the target. Pass version, feature and cgo tags explicitly when they apply.

```sh
./tigr-anything analyze-go tests/fixtures/go_project --target linux amd64 internal/platform/offset_linux.go internal/platform/offset_windows.go internal/rules/rules.go
```

The report lists excluded files, package imports, command entries, migration waves and starting packages. It distinguishes nonlocal imports from module imports missing from the inventory and blocks import cycles, `unsafe` and cgo. With no target, it analyzes the supplied inventory as preselected. The analyzer reads source without running Go. Package loading, implicit cgo file exclusion, directory discovery and full exported API extraction remain with the original build.

### Rank a Go CPU profile

Use the native CLI to collect and rank a CPU profile from a scratch copy of the owned [Go profiling fixture](tests/fixtures/go_profile):

```sh
/path/to/tigr-anything profile-go /usr/local/go/bin/go "$PWD" "$PWD/cpu.pprof" 90000 \
  --target linux amd64 hot/hot.go hot/hot_test.go -- ./hot \
  '-run=^$' '-bench=^BenchmarkWork$' -benchtime=500ms
```

On Windows use the native toolkit executable and Go path, and select `--target windows amd64`. Supply absolute paths to Go, the module root, and a new profile file. Pass one package after `--` followed by its `go test` flags. The tool runs from the requested Go module using `go -C` and writes the profile and its sibling test executable (`.test` on Linux, `.test.exe` on Windows). It owns the profiling and output flags. The timeout applies separately to the Go test and pprof process trees. Nonzero child exits and timeouts return status 2, and a failed attempt may leave partial scratch files.

To rank a profile collected separately, export its stack samples:

```sh
go test -run '^$' -bench '^BenchmarkWork$' -benchtime=500ms -o hot.test -cpuprofile cpu.pprof ./hot
go tool pprof -raw cpu.pprof > cpu.raw
/path/to/tigr-anything rank-go-profile "$PWD" cpu.raw --target linux amd64 hot/hot.go hot/hot_test.go
```

On Windows use the native toolkit executable, `hot.test.exe` and `--target windows amd64`. Use the absolute project path recorded in the profile and the same file selection, target and tags as the original Go build. Export the raw text as UTF-8. Profiles with stripped paths that cannot be matched to the inventory require a new capture with source paths.

The native CLI reads the saved CPU sample dump and returns `tigr-anything/go-cpu-profile@1` JSON. It reports total sampled CPU time, project exclusive time, and up to 20 hotspots and eligible candidates. Function rows show exclusive and cumulative nanoseconds and the nearest named inventoried callers. Recursive frames count once for cumulative time in each sample. Both commands accept Go CPU samples in nanoseconds, support inline frame records, and require positive samples attributed to the source inventory.

### Plan a Python port with the CLI

```sh
./tigr-anything analyze-python tests/fixtures/python_src_layout --source-root src --entry src/worker.py src/helper.py src/worker.py
```

Supply 1 to 256 project-relative Python files, including any tests you want referenced in the report. The optional `--source-root` is the import base. Repeat `--entry` for multiple explicit entries, or omit it to infer simple scripts, `__main__.py` and main guards. The report includes the dependency waves, grouped cycles, reachable starters, unresolved imports and blocked prerequisites. Analysis reads source without importing it. Review dynamic imports, generated sources and packaging configuration with the original build.

## Port Android screens and SQL

```text
tigr-anything ui spec --android <project> <out-dir>
tigr-anything ui spec next <out-dir> | done <out-dir> <card>
tigr-anything sql <project-root> [--json] [--out DIR] [--tests]
```

`ui spec --android` reads res/layout, res/menu, res/values and drawables plus Java/Kotlin, and writes one card per view with resolved values and the file:line that handles it. `coverage.md` states what the cards miss (views built in code, listeners outside any card, Compose); `platform.md` lists the platform classes imported. Nothing is built or run.

## Record, replay, and gate a CLI port

Build the full native CLI from the repository root with these modules in `modules/` (versions in `tigr.modules.lock`; their dependencies come with them) and your platform's adapters. On Windows replace `linux` with `windows`, use `-o tigr-anything.exe` and also install `tigr_win32`.

```sh
for module in tigr_json tigr_fs tigr_xxhash tigr_process tigr_net tigr_websocket tigr_image; do daomai install -y "$module"; done
daomai build cli/native.tg --path . --path modules --path cli/linux --path anything/scan/linux --release -o tigr-anything
```

Save a UTF-8 case manifest. Every case has a unique `id`, an `argv` array of literal arguments, and optional `stdin` bytes.

```json
{"cases":[
  {"id":"workload","argv":["6000000"]},
  {"id":"bad-input","argv":["invalid"],"stdin":[0,255]}
]}
```

```sh
./tigr-anything record ./original cases.json reference.tac 5000
./tigr-anything replay ./candidate reference.tac 5000
./tigr-anything gate reference.tac workload ./original ./candidate 5 5000 1100
```

Use executable paths and a per-run timeout in milliseconds. Recording runs the original twice and publishes only matching observations. The gate uses one saved reference for both executables, replays every case, and times the selected case with one warmup followed by the requested number of measured pairs. Every warmup and measurement must match the saved capture. The last required argument is the permitted elapsed-median ratio in permille. For example, `1100` permits 110% of the original median. Append optional CPU and RSS ratios in that order. Use `0` to omit an optional ratio. The report includes elapsed samples and summaries. When an optional gate is requested, it also includes per-trial samples and the OS accounting scope.

Exit status is 0 for pass, 1 for a behavior or measured performance regression, and 2 for invalid input, failed execution or publication, or missing measurement resolution. The CLI gate covers captured process behavior and performance. Use the original project's build, test, lint and quality checks for full port acceptance.

## Run the MCP server and local plugin

MCP uses the [stdio transport](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports) and the 2025-06-18 lifecycle. Build from the repository root. The full native CLI and the MCP server use [tigr_json](https://github.com/conkiubebong/tigr_json), vendored in `modules/tigr_json` at the version recorded in `tigr.modules.lock`. The `from anything import ...` API does not use it. The portable CLI uses it for the `scan` report.

```sh
daomai build mcp/main.tg --path . --path modules --path cli/linux --path mcp/linux --path anything/scan/linux --release -o tigr-anything-mcp
```

On Windows replace each `linux` directory with `windows` and build `tigr-anything-mcp.exe`. The [.mcp.json](.mcp.json) points to `tigr-anything-mcp` on the agent process's PATH. The [local Codex plugin manifest](.codex-plugin/plugin.json) points to that configuration and the bundled Skill. A generic stdio client can instead use the executable's absolute path as its command.

| MCP tool | Input | Result |
| --- | --- | --- |
| `analyze_rust` | `root`, optional `entry` | The same dependency-first report as CLI `analyze-rust`. |
| `analyze_go` | `root`, `files`, optional `target` object with `goos`, `goarch` and optional `tags` | CLI-equivalent report plus structured module, packages, command entries, waves and starts. With a target it includes `excludedFiles`. |
| `analyze_python` | `root`, `files`, optional `sourceRoot` and `entries` | CLI-equivalent report plus structured `entryPaths`, `startHere`, `groups` and `units`, including import, risk and wave data. |
| `rank_python_profile` | `root`, `files`, `profile`, optional `sourceRoot` and `entries` | Reads an existing CPython `.pstats` file and returns the same structured hotspot and candidate report as CLI `profile-python`. |
| `diff_recordings` | `reference`, `candidate` | Match boolean and the same mismatch report as CLI `diff`. |
| `diff_library_recordings` | `reference`, `candidate` | Match boolean and the same library-call mismatch report as CLI `diff-library`. |
| `compiler_capabilities` | none | The compiler MCP contract: stdio transport, `mcp` feature, `ui-debug` implication and DaomaiUI inspector server. |
| `project_scan` | `root`, optional `state`, `offset`, `limit`, `maxBytes` | `scan@1` totals and one page of files. Writes the scan index only when `state` is given. |
| `project_summary` | `root` | File counts by language, kind and top directory, without file names. |
| `graph_build` | `root`, `state` | Builds the project graph into `state` and returns its counts. |
| `graph_query` | `state`, `op` (`neighbors`, `find`, `path`, `stats`), `key`, `to`, `direction`, `kind`, `name`, `kinds`, `maxDepth`, paging | The `tigrgraph` answer for that question. |
| `graph_impact` | `state`, `keys`, `maxDepth`, paging | What reaches the keys, with depth. |
| `symbol_list` | `root`, optional `file`, `name`, paging | One page of `symbols@1`. |
| `symbol_context` | `root`, `id`, optional `maxBytes` | One symbol's source and the imports of its file. |
| `context_packet` | `root`, `state`, `id`, optional `budgetBytes` | Source, imports, signatures of directly imported files and related test files, with omitted counts, a fingerprint and a token estimate. |

Paging is `offset`, `limit` (default 50, at most 200) and `maxBytes` (default 32768, 4096 to 262144). A page shrinks until it fits; no tool returns a whole graph or repository by default. The graph tools use TigrGraph 0.1.x or 0.2.x from the server's `TIGRGRAPH` environment variable. `graph_build`, and `project_scan` with `state`, write only under `state`. `context_packet` needs a graph built for the same root, reports changed files as `graphStale`, recognises tests by file name and does not analyze callers or callees. `budgetBytes` bounds source and list entries, not the surrounding metadata; the token figure is `usedBytes/4`, an estimate.

The server handles one request at a time over a local connection, with UTF-8 request lines up to 65,536 bytes. The tools read paths under the server process's OS permissions. The tools share their core actions with the CLI. `compiler_capabilities` identifies the paired compiler through `daomai mcp --json`; the compiler-wide feature `mcp` implies `ui-debug`, including manifest builds. The plugin setup uses an already built executable and requires no separate runtime process beyond the MCP server itself.

For a direct compiler check, run `daomai mcp --json`. For an MCP-selected
DaomaiUI build, pass `--features mcp`; the compiler accepts this built-in
feature for standalone and manifest builds and activates `ui-debug`.

## Install and use the Tigr core

```sh
daomai install tigr-anything
```

## Capabilities

The source distribution ID is `tigr-anything`. Its import is `anything`, and `from anything import ...` needs no third-party Tigr module (`anything.wire` and the C and Cargo analyzers import `tigr_json`). For the agent Skill, CLI, MCP server and plugin configuration, use the [portable toolkit bundle](#portable-toolkit-zip). The verified targets are Windows x64 and glibc Linux x64.

| Task | Public import and runtime |
| --- | --- |
| Discover Rust crate files, find declared symbols and suggest dependency-first port candidates | Source preview. CLI `analyze-rust` or `anything.analyze_rust_project`. |
| Inventory Cargo members and targets, resolve platform and feature dependencies, and rank migration starters | Native CLI `analyze-rust-workspace` with a local Cargo executable. See [Plan a Cargo workspace port](#plan-a-cargo-workspace-port). |
| Inspect C/C++ user includes and rank translation-unit groups | Native CLI `analyze-c` with a local GCC executable and a JSON inventory. See [Plan a C or C++ port from compiler includes](#plan-a-c-or-c-port-from-compiler-includes). |
| Filter Go source by target and build tags, then plan dependency-first groups | CLI `analyze-go`, MCP `analyze_go`, or `anything.analyze_go_project` and `anything.analyze_go_target`. |
| Analyze Python source, find entry points and exports, build an import graph, and rank migration candidates | CLI `analyze-python`, MCP `analyze_python`, or `from anything import analyze_python_project`. Runs in the interpreter and in native builds. See [Analyze and rank a Python port](#analyze-and-rank-a-python-port). |
| Collect Go benchmark CPU profiles and rank hotspots and callers | Native CLI `profile-go`, `rank-go-profile` and the Tigr `decode_go_cpu_profile` API. See [Rank a Go CPU profile](#rank-a-go-cpu-profile). |
| Record and replay loopback HTTP requests with optional service launch, per-case UUID or JSON normalization, and response bindings across steps | Native CLI `record-http`, `replay-http`, `record-http-app`, `replay-http-app`. See [Record and replay HTTP cases](#record-and-replay-http-cases). |
| Verify saved HTTP response behavior | CLI `diff-http` or the `anything.decode_http_response` and `anything.compare_http_response` APIs. See [Compare saved HTTP responses](#compare-saved-http-responses). |
| Profile a real Python workload, inspect caller counts, and rank measured hot functions for porting | Source checkout native CLI `profile-python`, or `profile_python` in `anything.process.windows.profile` or `anything.process.linux.profile`. `read_python_pstats` and `rank_python_profile` also run in the interpreter. See [Profile a Python workload](#profile-a-python-workload). |
| Inspect the optional Python bridge experiment | Source preview. `from anything import generate_python_i64_bridge`. The generated wrapper uses CPython `ctypes` to call a DaoMai DLL or shared object for a signed-integer test slice. See [Bridge Python calls to native Tigr](#bridge-python-calls-to-native-tigr). |
| Record stable library cases and verify a new harness against a saved reference | Native CLI `record-library`, `verify-library` and `diff-library`. The MCP `diff_library_recordings` compares saved suites. |
| Verify direct library calls against observations from a source-language library | Source preview. `from anything import I64UnitCase, I64UnitOutcome, verify_i64_unit`. Covers signed integer returns, mapped errors, post-call argument vectors, and exact stdout and stderr. See [Verify a standalone Tigr library](#verify-a-standalone-tigr-library). |
| Inventory project manifests and get a basic CLI migration checklist | `from anything import plan_cli`. Runs in the interpreter and in native builds. |
| Compare exit status, stdout and stderr, and read or write versioned CLI captures | `from anything import compare_result, compare_suite, read_recording, write_recording`. Runs in the interpreter and in native builds. |
| Run, record and replay a CLI suite, verify stability, and stop a process tree on timeout | `anything.process.windows.cli` or `anything.process.linux.cli` for `record_cli` and `replay_cli`. Use `anything.process.windows.process` or `anything.process.linux.process` for `run_process`. These adapters require native builds. |
| Benchmark a candidate CLI against an original Rust or other native executable and gate regressions | Source preview. `benchmark_cli` in `anything.process.windows.benchmark` or `anything.process.linux.benchmark`, with elapsed, CPU time and peak RSS gates. See [Verify and benchmark a Rust-to-Tigr port](#verify-and-benchmark-a-rust-to-tigr-port). |

## Compare CLI output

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

## Record and replay HTTP cases

Start the original and candidate HTTP services on local IPv4 ports. Create a case manifest such as:

```json
{"cases":[
  {"id":"echo","method":"POST","path":"/echo?view=raw","headers":{"Content-Type":"application/octet-stream"},"body":[0,255]},
  {"id":"head","method":"HEAD","path":"/health"}
]}
```

```sh
./tigr-anything record-http 8081 cases.json reference.tac 5000
./tigr-anything replay-http 8082 reference.tac 5000
```

Use the full native toolkit on Windows x64 or glibc Linux x64. The tool opens one connection per case to `127.0.0.1`, sends the method, target, headers and exact body, and reads the response until the peer closes. It supplies Connection and Content-Length and defaults Host to `127.0.0.1`. For already running services, the caller starts and resets them. Use the managed commands below to start a fresh process per sweep.

Recording runs the entire suite twice and publishes the tagged HTTP recording only when the decoded responses agree. Replay uses the requests stored in the recording. Case timeouts cover the transport worker and apply per request. Status 0 indicates a match, 1 a behavior difference and 2 an invalid input or failed exchange. Cases use the same response comparison rules as `diff-http` by default. This workflow currently supports plain HTTP/1.x on loopback. TLS and external effects remain separate.

### Normalize dynamic UUIDs

Add `"normalize": "uuids"` to a case to accept changing UUIDs in its response header values and UTF-8 body. For example, an endpoint returning a fresh request identifier can use:

```json
{"cases":[{"id":"new-request","method":"GET","path":"/new-request","normalize":"uuids"}]}
```

The tool compares standalone hexadecimal UUID shapes delimited by ASCII punctuation, whitespace, or the start or end of the field. Tokens attached to identifiers or non-ASCII characters stay exact. Bodies stay byte-for-byte if either body has invalid UTF-8. The recorded request and response bytes stay intact, and replay reads the comparison setting from the recording. The status, header presence, and other bytes remain subject to the usual comparison rules.

### Compare JSON without requiring the same formatting

Set `"normalize": "key-order"` or `"normalize": "json"` on an HTTP case. The toolkit compares JSON objects by key and preserves array order. Equivalent string escapes and whitespace around JSON syntax can differ. It also compares JSON objects or arrays on corresponding lines in a newline-delimited body while preserving other lines and line order.

The mode compares valid UTF-8 body content. Number spellings remain exact. A changed record containing duplicate keys or invalid JSON still produces a body mismatch. Status and headers use the usual HTTP comparison rules. The original wire bytes and comparison policy are saved in the recording.

### Record a stateful HTTP flow

Add a `flow` object to cases that capture a response value or reuse a binding. Cases run in manifest order. This example opens a resource and reads it using the identifier returned by that same service.

```json
{"cases":[
  {"id":"create","method":"POST","path":"/items",
   "flow":{"expect_status":201,"capture":{"item":"/id"}}},
  {"id":"read","method":"GET","path":"/items/{{item}}",
   "flow":{"expect_status":200,"response_refs":{"/id":"item"}}}
]}
```

Each flow step declares a final status from 200 through 599. A JSON pointer may capture a nonempty string or a signed or unsigned 64-bit integer from the response body. Use the binding as a whole path segment in a later flow step. The toolkit percent-encodes the resolved value and rejects dot segments. A response reference checks that the field equals its binding within that run. The comparison masks only the declared fields and preserves their scalar types. Other response fields remain subject to comparison.

Both recording sweeps and candidate replay start with fresh bindings. Use managed commands when the service also needs a fresh process or workspace. Recordings store the path templates, flow instructions, and original response bytes. Replay resolves templates anew from live candidate responses. A wrong status, missing binding, or failed reference stops the flow. Binding substitution is supported in path segments, and captures and references address JSON body fields.

### Launch a service for each HTTP sweep

Use the managed commands when the toolkit should start the services itself:

```sh
./tigr-anything record-http-app 8081 cases.json reference.tac 5000 10000 \
  /scratch/original-a /scratch/original-b /absolute/original-server '{port}'
./tigr-anything replay-http-app 8082 reference.tac 5000 10000 \
  /scratch/candidate /absolute/tigr-server '{port}'
```

Provide absolute executable paths and create separate workspace directories before running the commands. Recording starts a fresh service for each sweep and replay starts one candidate. The toolkit substitutes a standalone `{port}` argument with the specified port. Pick idle ports and use a service that can immediately rebind the recording port between sweeps. The candidate can use a different port.

To initialize named files and wait for an application health check, add `--seed FILE` and `--ready-path PATH` before the executable:

```sh
./tigr-anything record-http-app 8081 cases.json reference.tac 5000 10000 \
  /scratch/original-a /scratch/original-b --seed seed.json --ready-path /ready \
  /absolute/original-server '{port}'
./tigr-anything replay-http-app 8082 reference.tac 5000 10000 \
  /scratch/candidate --seed seed.json --ready-path /ready \
  /absolute/tigr-server '{port}'
```

```json
{"root":"/absolute/snapshot","files":["state/start.txt","config.bin"]}
```

The seed manifest lists up to 256 regular files, with up to 16 MiB per file and 32 MiB total. The toolkit reads their exact bytes once per command. It checks both recording destinations before starting either sweep, creates missing parent directories and creates only new files. Use a fresh workspace for each sweep. Use the same seed manifest for replay, since the recording stores HTTP cases and observations. A failed transfer or launch may leave newly created files in the caller's workspace. Use directories under your control without concurrent edits.

By default the startup timeout waits for a TCP listener. With `--ready-path`, the service must return a complete 2xx response to GET and close the connection. The health exchanges are separate from the recorded suite. Each recorded request has its own timeout. The toolkit stops the service and its descendants after a completed or failed sweep. Service stdout and stderr go to a sink. Environment overrides and external effects remain caller tasks.

## Compare saved HTTP responses

Compare two complete HTTP/1.0 or HTTP/1.1 wire captures from the same request:

```sh
./tigr-anything diff-http reference.http candidate.http
./tigr-anything diff-http reference-head.http candidate-head.http --head
```

Build the analysis CLI or use the full native toolkit. On Windows use `tigr-anything.exe`. The interpreter also supports this command through `daomai run --path . --path anything/scan/windows --path cli/windows cli/main.tg -- diff-http …`.

The comparison checks the final status, relevant headers and exact decoded body bytes. It treats header names case-insensitively, ignores framing and volatile fields such as Date, checks the presence of ETag and Last-Modified, and compares Content-Type parameters independently of their order. It reports status and header differences and the first differing body byte. Exit status is 0 for a match, 1 for differences and 2 for invalid input. A capture may use Content-Length, chunked transfer or connection-close framing. Use `--head` for HEAD responses. Capture one final response per file, with at most 4 MiB on the wire and 1 MiB of decoded body. Interim responses and content decompression remain outside scope. Use the [HTTP case workflow](#record-and-replay-http-cases) for live replay.

## Analyze and rank a Python port

Create `main.py` alongside `math_ops.py` in a project. In this example, `main.py` imports the local function `double`.

```python
# math_ops.py
def double(value: int) -> int:
    return value * 2
```

```python
# main.py
from math_ops import double

if __name__ == "__main__":
    print(double(3))
```

Save the following as `analyze.tg` in the same directory and run `daomai run analyze.tg`.

```tigr
from anything import PythonPortPlan, analyze_python_project

plan: PythonPortPlan = analyze_python_project(".", "", ["main.py", "math_ops.py"], [])
for step in plan.groups:
    print(step.wave, step.id, step.dependencies)
print(plan.start_here)
```

`math_ops.py` is in wave 0 and `main.py` is in wave 1. The result includes file-level import edges, tests that reference a file, exports, unresolved imports and static risk flags. Files below the source root are grouped by folder. Mutually dependent groups are collapsed into one port step. Each group's dependencies are in earlier waves.

Pass a project-relative source root such as `"src"` and list its project-relative Python paths. Include test paths if their imports should count as test references. Explicit entry paths override detection. Automatic detection recognizes simple `[project.scripts]` entries, `__main__.py` and main guards. If no entry is found, the full inventory is in scope.

The starter list favors reachable groups with visible callables and no blocked prerequisites. It uses readiness and static value from approximate size, loops, incoming edges, test references and risk flags. It is a migration heuristic. The scanner expects an explicit UTF-8 Python inventory and supports static imports and simple literal `__all__`. Full Python AST and type analysis, arbitrary `sys.path` changes, dynamic imports, dependency-to-native-library mapping and other languages are outside the analysis scope.

## Profile a Python workload

Use the full native CLI from the source checkout or a locally built toolkit bundle. From this checkout on Linux, run:

```sh
project="$PWD/tests/fixtures/python_profile"
./tigr-anything profile-python /usr/bin/python3 "$project" fixture.pstats 10000 \
  --entry bench.py bench.py payload.py -- "$project/bench.py" 250000
```

On Windows use `tigr-anything.exe` and pass the path to a native CPython executable. Supply an absolute project root for attribution, a new `.pstats` file in scratch, and the same inventory and optional `--source-root` and `--entry` flags as `analyze-python`. After `--`, pass a Python script path or `-m module` followed by literal workload arguments. The workload inherits the current working directory and runs with empty stdin.

The CLI prints one `tigr-anything/python-profile@1` JSON report on success. It lists the top 20 measured hotspots and top 20 eligible candidates with call counts, self and cumulative nanoseconds, caller records, and the share of project self time. It returns status 2 when the workload fails, times out, or has no functions in the inventory. Child output is captured by the runner. The profile file may be empty or incomplete after a failed run. Use a fresh path for each attempt.

To rank an existing `.pstats` file through MCP, call `rank_python_profile` with the profile path and the same project root and file inventory. Read `structuredContent.candidates` for port candidates and `structuredContent.hotspots` for measured functions. The tool reads the profile and sources under the server's OS permissions. It reports a tool error for missing or malformed stats or when none of the functions appear in the inventory.

### Profile through the Tigr API

Use the `main.py` and `math_ops.py` example above. Save this as `profile.tg`. Build with `daomai build profile.tg --path SOURCE -o profile`, then run `./profile /usr/bin/python3 /absolute/project` from a scratch directory. On Windows import `anything.process.windows.profile`, use `profile.exe`, and pass the Windows Python executable and project paths.

```tigr
import sys
from anything import PythonHotspotReport, PythonPortPlan, PythonProfileRun
from anything import analyze_python_project, rank_python_profile
from anything.process.linux.profile import profile_python

count: int = len(sys.argv)
python: str = sys.argv[count - 2]
root: str = sys.argv[count - 1]
plan: PythonPortPlan = analyze_python_project(root, "", ["main.py", "math_ops.py"], [])
run: PythonProfileRun = profile_python(python, [root + "/main.py"], [], 10000, "workload.pstats")
assert run.process.kind == "exit" and run.process.capture.status == 0
report: PythonHotspotReport = rank_python_profile(root, plan, run.functions)
for candidate in report.candidates:
    print(candidate.path, candidate.function.location.name, candidate.function.metrics.self_ns)
```

Supply an unused profile path in a private scratch directory. Script and `-m` module workloads use CPython's standard-library profiler. Stdout, stderr, exit status and tree timeout are handled by the native runner. The caller owns the `.pstats` file. When the workload fails or times out, the result retains the process outcome and provides no decoded functions.

The portable reader decodes cProfile recordings up to 8 MiB and reports calls, recursive call counts, self and cumulative nanoseconds and incoming caller edges. It was checked with CPython 3.11 on Windows x64 and 3.13 on Debian WSL x64. Use an absolute project root for absolute paths in the report. Ranking uses measured self time for files in the static plan. The candidate list filters by source scope, public callables and blocked dependencies. cProfile traces calls and adds overhead. These measurements help locate work to investigate and cannot establish a performance gain by themselves. Thread profiling, subprocess attribution, I/O-wait subtraction, batching advice and other language adapters remain outside this preview.

## Port Go and Rust functions

`adapters/python/tigr_unit.py` runs the same `bridge`, `record`, `diff`, `gate`, `enable`, `disable` loop for a `.go` or `.rs` file. `record` runs the original through a temporary test (a Go overlay, or a copy of the crate), so the source tree is not edited. `enable` renames the original and generates a function of the same name that loads the gated library; `disable` restores the exact bytes.

| | Go | Rust |
| --- | --- | --- |
| Functions | Top level, not generic, not methods | Free functions at the top level of a file in a single crate |
| Types | integers, `float32`, `float64`, `bool`, `string`, `[]T`, `map[string]T` | integers, `f32`, `f64`, `bool`, `String`, `&str`, `Vec`, slices, `HashMap` and `BTreeMap` with `String` keys |
| Errors | `error` result | `Result<T, String>` |
| Enabled on | windows/amd64 | 64-bit Windows |

Known differences the gate cannot see: a nil slice or map returns as empty; wrapped or sentinel errors keep only their text; calls into one unit are serialized. Integer overflow that wraps in the original must be written out in the port. Check with `python tests/e2e/native_unit_loop.py DAOMAI TIGR_JSON_DIR EMPTY_SCRATCH [go] [rust]`.

## Port one Python function at a time

Source preview, checked on Windows x64 with CPython 3.11 and DaoMai 0.2.4. The adapter runs on the original's Python, builds with DaoMai and needs a [tigr_json](https://github.com/conkiubebong/tigr_json) source folder that contains a single `tigr_json.tg` file (the v0.1.x layout; the vendored package layout is not accepted yet).

```sh
export DAOMAI=/path/to/daomai TIGR_JSON=/path/to/tigr_json
python adapters/python/tigr_unit.py bridge app/textkit.py word_counts
python adapters/python/tigr_unit.py record app/tigr/textkit_word_counts
# write the Tigr code in app/tigr/textkit_word_counts/port.tg
python adapters/python/tigr_unit.py diff app/tigr/textkit_word_counts
python adapters/python/tigr_unit.py gate app/tigr/textkit_word_counts
python adapters/python/tigr_unit.py enable app/tigr/textkit_word_counts
python adapters/python/tigr_unit.py disable app/tigr/textkit_word_counts
```

The function needs type annotations using `int`, `float`, `bool`, `str`, `list[T]` or `dict[str, T]`, and may return `None`. `record` captures the return value or built-in exception, stdout, stderr and the arguments after the call. `gate` requires a current recording, a finished port, a native build, every recorded case and fresh generated inputs. `enable` appends one marked block to the original module and `disable` removes it. Arguments outside the declared types go to the Python original, as does every call when `TIGR_ANYTHING_DISABLE` is set.

**Use DaoMai 0.2.4 or later.** It raises a runtime fault in a library (bad index, missing key, invalid `int()` conversion, integer overflow) as an exception, which `diff` reports as a mismatch. With an earlier compiler the fault ends the host process. Overflow of fixed-width types and exhausted memory or stack still end it. Passing `gate` covers the tested inputs only.

Recording runs the original's real code. Work on a copy when it has side effects. See the [end-to-end test](tests/e2e/python_unit_loop.py).

## Bridge Python calls to native Tigr

In a fresh bridge project, save this as `generate.tg` and run `daomai run --path SOURCE generate.tg`, where `SOURCE` is the tigr-anything checkout.

```tigr
import fs
from anything import PythonI64BridgeSources, PythonI64Function, generate_python_i64_bridge

generated: PythonI64BridgeSources = generate_python_i64_bridge(
    [PythonI64Function("identity", ["value"])]
)
fs.write_text("tigr.toml", generated.manifest)
fs.write_text("bridge.tg", generated.exports)
fs.write_text("port.tg", generated.port)
fs.write_text("python_bridge.py", generated.wrapper)
```

Replace the fail-closed starter in `port.tg` with the Tigr implementation.

```tigr
def identity(value: int) -> int:
    return value
```

Build with `daomai build --lib=python_i64_bridge --path SOURCE --release`. Save this as `consumer.py`, then run `python3 consumer.py`. On Windows use the generated `python_i64_bridge.windows-x64.dll` filename and a 64-bit CPython with `ctypes`.

```python
from python_bridge import Bridge

def identity(value: int) -> int:
    return value

bridge = Bridge("./python_i64_bridge.linux-x64.so")
identity = bridge.bind(identity)
bridge.enable()
assert identity(7) == 7
bridge.disable()
assert identity(7) == 7
```

The wrapper starts disabled, checks the native contract at enable, and preserves the original function's signature and default arguments. Choose top-level Python functions with up to four signed 64-bit parameters and signed 64-bit results. Arguments outside this boundary go to Python before dispatch. The port must preserve arithmetic within that value domain. Common built-in errors cross with their UTF-8 messages up to 4096 bytes. Native errors do not trigger a second invocation in Python.

This experimental adapter compares selected calls during development. The acceptance workflow uses the direct Tigr API with the original implementation and its runtime absent. Binding is explicit. Existing code that already saved the original function keeps that reference. Classes, variable arguments, mutable object and print capture, and in-place source rewriting are outside this bridge slice. Use only trusted local shared libraries. The wrapper holds the CPython GIL while calling the Tigr export.

## Record and replay a complete CLI suite

A native Tigr caller can drive recording and replay (since v0.1.3). Import the two functions from `anything.process.windows.cli` on Windows x64 or `anything.process.linux.cli` on glibc Linux x64 (`anything.cli_windows` / `anything.cli_linux` in the published v0.1.x packages).

```tigr
from anything import CliInvocation, CliWorkflowResult
from anything.process.linux.cli import record_cli, replay_cli

cases: list[CliInvocation] = [
    CliInvocation("greeting", ["%s", "hello"], []),
    CliInvocation("empty", ["%s", ""], [])
]
recorded: CliWorkflowResult = record_cli("/usr/bin/printf", [], cases, 1000, "reference.tac")
assert recorded.ok()
checked: CliWorkflowResult = replay_cli("/usr/bin/printf", [], "reference.tac", 1000)
assert checked.ok()
```

Build with `daomai build`. Choose a unique case ID and supply argv and stdin for each input. Both calls take an executable path and a prefix for arguments belonging to that command, such as a script path. The recording contains only the per-case arguments, so the original and candidate can use different prefixes.

Recording runs the original twice per case and replaces the destination only after both runs agree and every capture succeeds. Replay runs every recorded input and collects process errors and comparison differences. A timeout applies per invocation. `CliWorkflowResult.ok()` requires a complete match, and the report exposes process errors, differences and recording publication failures.

The interpreter can still use `plan_cli`, the comparison functions and the portable recording API. For source use, put `anything/` inside the consumer's `modules/` directory or pass the checkout with `--path`.

## Verify a standalone Tigr library

Record calls against the original library, then call the port through its Tigr import. Compare both sets of observations using `verify_i64_unit`. The owned fixture uses the Rust implementation to produce test data. A separate Tigr consumer imports the port directly and checks both signed integer return values and errors, including argument mutations.

```python
from anything import I64UnitCase, I64UnitOutcome, verify_i64_unit

def credit(arguments: list[int]) -> int:
    arguments[0] += arguments[1]
    return arguments[0]

original: I64UnitCase = I64UnitCase("credit", [5, 10], [15, 10], I64UnitOutcome(15, "", ""))
arguments: list[int] = original.arguments[:]
value: int = credit(arguments)
port: I64UnitCase = I64UnitCase("credit", original.arguments, arguments, I64UnitOutcome(value, "", ""))
assert len(verify_i64_unit([original], [port])) == 0
```

Use stable case IDs and start each call with a fresh argument vector. Capture supported errors as a name and exact message. The verifier checks full case coverage and changed inputs. For already collected observations, attach both byte streams using `case.set_output(stdout, stderr)`. Richer types and effects outside those observations are outside this verifier's scope.

### Capture library calls in a native harness

Import `capture_i64_unit(executable, prefix, name, arguments, timeout_ms)` from `anything.process.windows.library` or `anything.process.linux.library`. The runner launches the executable with the prefix followed by decimal signed integer arguments. It captures the library's actual stdout and stderr, including NUL bytes. The harness calls the library directly, reports the mapped outcome and post-call arguments, and exits zero. A launch failure, timeout, unexpected exit or malformed result raises `ValueError`.

A Tigr harness uses `encode_i64_call_footer(after, outcome)` and writes the returned bytes to stdout after flushing the library output. The footer has a signed little-endian 64-bit return, the error name and message, a little-endian 32-bit count and the signed 64-bit post-call arguments. Each text field is a little-endian 32-bit count followed by that many 32-bit Unicode scalar values. End with the little-endian 32-bit payload length and the four bytes `TAU1`. A harness for another source language can emit that same footer. The collector removes it before comparing stdout. See the [Rust and standalone Tigr fixture](tests/fixtures/rust_library_output).

### Save and replay a library suite

Give each case a unique ID and an array of signed 64-bit integer arguments.

```json
{"cases":[{"id":"credit","arguments":[5,1,10]},{"id":"arity","arguments":[]}]}
```

```sh
./tigr-anything record-library ./rust-harness ledger.json reference.tal 4000 observe
./tigr-anything verify-library ./tigr-harness reference.tal 4000 observe
./tigr-anything record-library ./tigr-harness ledger.json candidate.tal 4000 observe
./tigr-anything diff-library reference.tal candidate.tal
```

Use locally built harnesses that emit TAU1. The optional arguments after the timeout are passed verbatim before each case's decimal operands. In this example `observe` selects the fixture's normal mode. Recording publishes a TAL1 suite atomically after two matching runs. Verification reuses the saved inputs, and the diff command reads only the saved suites. Diagnostics distinguish returns, errors, argument mutations, stdout and stderr. Exit status 0 means success, 1 means a mismatch and 2 means a malformed input, incomplete harness run or publication failure.

## Verify and benchmark a Rust-to-Tigr port

Use the owned checksum fixture from a scratch directory. It builds a Rust reference and a Tigr candidate, records the Rust CLI, verifies the Tigr replay, and checks that a planted Tigr regression fails. It then runs alternating benchmark pairs using the same workload and checks every run against the reference capture.

```sh
rustc SOURCE/tests/fixtures/rust_to_tigr/workload.rs -C opt-level=3 -C overflow-checks=yes -C panic=abort -C codegen-units=1 -C lto=fat -o reference
daomai build SOURCE/tests/fixtures/rust_to_tigr/workload.tg --release -o candidate
daomai build SOURCE/tests/unit/rust_to_tigr.tg --path SOURCE --path SOURCE/tests/hosts/benchmark/linux --release -o verify
./verify "$PWD/reference" "$PWD/candidate"
```

On Windows use the `SOURCE/tests/hosts/benchmark/windows` path and `.exe` output names. `benchmark_cli` accepts two `CliCommand` objects, one shared `CliInvocation`, the number of measured repetitions, warmups, and a per-run timeout.

`CliBenchmarkReport` exposes raw samples, median, and nearest-rank p95. `gate_cli_benchmark(report, 1100)` permits a candidate median up to 110% of the reference. It returns `behavior` when outputs differ and `regression` when matched samples exceed the threshold. A run that fails or has insufficient clock resolution has a separate status.

Wall time in milliseconds includes process startup, descendant handling, and capture. The parallel `reference_usage` and `candidate_usage` lists expose user and system CPU time in microseconds and peak resident memory in bytes for each accepted timed trial. `gate_cli_resource(report, "cpu_us", 1100)` and `gate_cli_resource(report, "peak_rss_bytes", 1100)` apply the same median ceiling to those counters. Missing observations or mixed scopes return `incomplete`. A zero median returns `resolution`, which can occur for small processes on WSL or short CPU samples on Windows.

Windows reports the original process's CPU time and peak working set. Linux counter scope includes the original process and descendants whose usage it collected by waiting. Linux peak RSS is the largest process peak in that scope. Compare both executables on the same host and with a matching process model. These measurements cover one CLI workload. CPU cycles, allocation tracking, FPS, and assembly analysis require separate measurement.

## Native process capture

Import `run_process` from `anything.process.windows.process` for Windows x64 or `anything.process.linux.process` for glibc Linux x64. Build the caller with `daomai build`. These two adapters only run as native executables. The comparison and recording APIs also run in the interpreter.

```tigr
from anything import ProcessResult
from anything.process.linux.process import run_process

result: ProcessResult = run_process("/usr/bin/printf", ["%s", "hello"], [], 1000)
assert result.kind == "exit" and result.capture.status == 0
assert result.capture.stdout == [104, 101, 108, 108, 111]
```

Pass an executable path with a directory component, an argument list excluding the executable, stdin as bytes, and a timeout in milliseconds. The runner launches directly and inherits the environment and working directory. Windows uses Microsoft CRT quoting. Linux maps a signal death to a negative status. Windows returns the 32-bit exit status as a signed integer.

Only `kind == "exit"` has a completed capture. Other outcomes are `timeout`, `launch`, `invalid` and `io`. Read `operation` and `code` for diagnostics. Windows assigns the executable to a Job Object before it starts. Linux uses a dedicated subreaper and requires a readable `/proc/thread-self/children`. Both wait for descendant output even when the root exits first, and terminate the remaining tree on timeout. The capture's status belongs to the root executable.

The runner inherits the caller's filesystem and environment. Use trusted fixtures. Stream backing is seekable on both platforms. Each returned output stream and stdin are limited to 16 MiB, and output size is checked after the tree exits.

## API reference

Import each symbol with `from anything import <name>`.

| API | Behavior |
| --- | --- |
| `Difference(channel: str, offset: int)` | A channel of `exit`, `stdout`, `stderr` or `""` for a match. The offset is `-1` when no byte position applies. |
| `first_difference(expected: list[int], actual: list[int]) -> int` | Return the first unequal byte index, the shorter length for a prefix mismatch, or `-1` for equality. |
| `compare_result(expected_exit, actual_exit, expected_stdout, actual_stdout, expected_stderr, actual_stderr) -> Difference` | Check exit status, stdout and stderr in that order. |
| `CliPlan(manifests, entry_point, steps)`, `plan_cli(root: str, entry_point: str) -> CliPlan` | Inventory recognized manifest filenames in the project root and plan a caller-selected CLI entry point. |
| `decode_http_response(data, head_only=False) -> HttpResponseCapture` | Decode the status, headers and body of one complete HTTP wire capture. |
| `compare_http_response(expected, actual) -> list[Difference]` | Compare the final status, relevant headers and decoded body bytes. |
| `decode_go_cpu_profile(root, plan, raw) -> GoCpuReport` | Attribute saved Go CPU samples to an explicit port inventory. Function and caller weights are integer nanoseconds. |
| `analyze_python_project(root, source_root, paths, entry_paths) -> PythonPortPlan` | Extract static Python facts from the supplied file inventory, resolve imports and assign dependency waves and starter rankings. |
| `PythonPortPlan`, `PythonUnit`, `PortGroup` | Inspect entry paths, per-file dependencies and risks, groups, readiness, priority and starter recommendations. |
| `profile_python(python, workload, stdin, timeout_ms, profile_path) -> PythonProfileRun` | Run CPython cProfile via the native platform module. Requires a new output path. |
| `read_python_pstats(path)`, `decode_python_pstats(data) -> list[PythonFunctionProfile]` | Read measured function and caller metrics from CPython profile data. |
| `rank_python_profile(root, plan, functions, limit) -> PythonHotspotReport` | Attribute measurements to project files, rank by self time and report likely candidates for investigation. |
| `PythonI64Function(name, parameters)`, `generate_python_i64_bridge(functions) -> PythonI64BridgeSources` | Generate a Tigr shared-library project, fail-closed starter port, and opt-in Python wrapper for an explicit signed integer contract. |
| `Capture(status: int, stdout: list[int], stderr: list[int])`, `CliCase(name: str, args: list[str], stdin: list[int], result: Capture)` | Associate a completed capture with a case ID and inputs. `args` excludes the executable. Treat the supplied lists as read-only. |
| `write_recording(path: str, cases: list[CliCase])`, `read_recording(path: str) -> list[CliCase]` | Persist or load a complete suite. The format preserves Unicode arguments, empty arguments and arbitrary byte streams. Exit status must fit in a signed 32-bit integer. Invalid format or duplicate IDs raise `ValueError`. Use the native workflow API for atomic publication. |
| `CaseMismatch(name: str, channel: str, offset: int)`, `compare_suite(reference, candidate) -> list[CaseMismatch]` | Compare complete suites by ID. Reports missing or unexpected IDs, changed argv or stdin, and the first difference in each result. Empty reference suites or invalid IDs raise `ValueError`. |
| `run_process(executable: str, args: list[str], stdin: list[int], timeout_ms: int) -> ProcessResult` | Capture a native process tree using the platform module. Wait for the tree or terminate it on timeout. |
| `CliInvocation(name, args, stdin)` | Specify one case before any program runs. |
| `record_cli(executable, prefix, inputs, timeout_ms, path) -> CliWorkflowResult` | Record and recheck the original, then atomically publish a complete stable suite. |
| `replay_cli(executable, prefix, path, timeout_ms) -> CliWorkflowResult` | Run the candidate on every recorded case and collect differences and process failures. |
| `CliWorkflowResult`, `CliRunFailure` | Report suite length, per-case process diagnostics, comparison differences and any publication error. |
| `CliCommand(executable, prefix)`, `benchmark_cli(reference, candidate, case, repetitions, warmups, timeout_ms)` | Run alternating verified CLI trials and retain their elapsed samples and summaries. |
| `gate_cli_benchmark(report, median_limit_permille) -> str` | Gate the median elapsed time after behavioral verification. |
| `gate_cli_resource(report, metric, median_limit_permille) -> str` | Gate total CPU time (`cpu_us`) or peak resident memory (`peak_rss_bytes`) using complete, same-scope pairs. |
| `ProcessResult.usage: ProcessUsage` | Exposes `scope`, `user_us`, `system_us`, `cpu_us()`, and `peak_rss_bytes`. Unavailable counters are `-1`. |

## Verify from source

Use a scratch working directory. In these commands, `SOURCE` is a path to the module checkout. The fixture harness uses Python 3.

```sh
daomai run --path SOURCE/packaging/linux --path SOURCE/tests/e2e SOURCE/tests/e2e/capture_fixture.tg -- python3 original .
daomai run --path SOURCE SOURCE/tests/unit/comparison.tg
daomai run --path SOURCE SOURCE/tests/unit/workflow.tg -- record
daomai run --path SOURCE/packaging/linux --path SOURCE/tests/e2e SOURCE/tests/e2e/capture_fixture.tg -- python3 replay .
daomai run --path SOURCE SOURCE/tests/unit/workflow.tg
daomai build SOURCE/tests/unit/workflow.tg --path SOURCE --release -o workflow
./workflow
daomai build SOURCE/examples/check_recordings.tg --path SOURCE --release -o check-recordings
./check-recordings reference.tac matching.tac
./check-recordings reference.tac regressed.tac
```

On Windows use `python` and give native outputs the `.exe` extension. With a standalone compiler executable, add `--path` for the compiler source directory containing `rt/` if the runtime support files cannot be found. The regression command should return 1 and report one mismatch for each output channel and the exit status.

For native acceptance, build `SOURCE/tests/unit/process_runner.tg` and `SOURCE/tests/unit/native_workflow.tg` with `--path SOURCE` and the selected platform path `SOURCE/tests/hosts/process/linux` or `SOURCE/tests/hosts/process/windows`. Run each executable with the Python 3 executable path and `SOURCE/tests/fixtures/echo_cli.py` as arguments. Use an empty scratch directory for the native workflow test.

For analyzer acceptance, run `daomai run --path SOURCE SOURCE/tests/unit/python_analysis.tg -- SOURCE/tests/fixtures/python_port`. Build the same source with `daomai build` and pass the same fixture path to the native executable. The fixture covers lexical imports, package layout, entry discovery, cycles, dependency waves, and ranking.

For profiler acceptance, build `SOURCE/tests/unit/python_profile.tg` with `--path SOURCE` and the selected platform adapter path `SOURCE/tests/hosts/profile/linux` or `SOURCE/tests/hosts/profile/windows`. Copy the files in `SOURCE/tests/fixtures/python_profile` into a fresh scratch working directory. Run the test executable there with the Python 3 executable path and the absolute fixture directory as arguments. The test exercises both script and module workloads, writes `fixture.pstats`, and prints function and caller rows for `tests/e2e/check_python_pstats.py`.

For bridge acceptance, create `verified`, `stub`, and `wrong` under a scratch directory. Run `tests/unit/python_i64_bridge_generator.tg` with that directory as its argument. Copy `tests/fixtures/python_bridge/port.tg` into `verified` and build each generated project with `--lib=python_i64_bridge`. Run `tests/fixtures/python_bridge/check_bridge.py` with the scratch directory as its argument.

See the [module map](MODULE_MAP.md) for source ownership and imports. Available under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE).
