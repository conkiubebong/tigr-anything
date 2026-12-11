# Tigr Anything portable toolkit

Extract the entire archive. Run `bin/tigr-anything --version` and `bin/tigr-anything --help`. On Windows the executable has an `.exe` suffix. You may run it by absolute path from another directory. Linux needs glibc and Windows needs the system UCRT.

Use `analyze-rust <project-root> [entry.rs]` to inspect a crate. The analyzer reads source without running Cargo. For CLI ports, `record` reads a JSON suite with a `cases` array. Each case has `id`, `argv` and optional `stdin` bytes. `replay` runs the candidate on the saved inputs. `gate` verifies both executables against the saved reference before accepting timed results. Run `--help` for the exact command arguments. Use `profile-python` with an explicit CPython executable, project file inventory and workload to collect cProfile stats and rank measured hotspots as JSON. Use `rank-go-profile` with saved `go tool pprof -raw` text and the Go source inventory to rank sampled Go functions.

The local Codex plugin includes the Skill and launches the bundled MCP binary through `${PLUGIN_ROOT}`. Generic stdio MCP clients can use the absolute path to `bin/tigr-anything-mcp` as their server command. Use `.exe` on Windows. The MCP server exposes `analyze_rust`, `analyze_go`, `analyze_python`, `rank_python_profile`, `diff_recordings` and `diff_library_recordings`. For recording, replay and performance gates, use the native CLI. Use the Skill to guide the migration and verify the final port as a standalone Tigr library or executable.

See the [source repository](https://github.com/conkiubebong/tigr-anything) for the core `anything` import, API documentation, fixture sources and build instructions. The package identity and file digests are in `bundle.json`.
