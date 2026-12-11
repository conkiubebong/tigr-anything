---
name: tigr-anything
description: Plan a port of a library or application to standalone Tigr, inspect Rust, Go and Python sources, and check the candidate against recorded original behavior. Use when the requested deliverable is a Tigr port or verified migration plan.
---

# Tigr Anything

1. Identify the original's public boundary and obtain repeatable behavior observations. For a closed-source original, look for a license-compatible open-source implementation of the same feature and check the required behavior before using it as a source.
2. For a Rust crate, run `tigr-anything analyze-rust PROJECT_ROOT [ENTRY.rs]`. Port dependencies in wave order, group cycles together, and inspect unresolved paths and review notes before trusting the order. Use an explicit entry for a nonstandard Cargo target. For Python, run `tigr-anything analyze-python PROJECT_ROOT [--source-root DIR] [--entry FILE]... FILE...` with the source inventory. Check its recognized entries, external imports and test references. For Go, use `tigr-anything analyze-go PROJECT_ROOT --target GOOS GOARCH FILE...` with an explicit inventory. Supply additional tags with `--tag`, including applicable version and feature tags. Review excluded files, unresolved module imports and build constraints against the original package loader.
3. Write the implementation in Tigr. Test that the consumer runs independently with the original implementation and its runtime absent. Keep the original as a verification oracle.
4. For a library, call the Tigr API via its import and compare exact results, errors, supported post-call arguments and observed output. For signed-integer library calls, use a TAU1 native harness and `record-library` to save a stable suite. Run `verify-library` against the saved reference, or use `diff-library` for two completed suites. For CLI ports, use the native CLI to `record` the original, `replay` the candidate, and `gate` the pair against the saved reference. When both recordings already exist, `diff` compares them directly. Exit 1 signals a mismatch or measured regression. Exit 2 signals an incomplete check.
5. When choosing a Python hotspot, use the native CLI `profile-python` with a fresh stats path, the static file inventory, and a representative workload. Use its `candidates` list to prioritize investigation. Check behavior before accepting a performance result. Choose a representative workload, compare on the same host with declared build settings, and report measured counters and their scope. Keep correctness and safety guarantees intact.

When MCP is available, call `analyze_rust`, `analyze_go`, `analyze_python`, `diff_recordings` or `diff_library_recordings` with the equivalent paths. Use the Python tool's `groups` and `units` fields to read dependency waves and blockers programmatically. The tool response includes the report and, for comparison, a `matched` boolean.

Read the [toolkit README](../../README.md) for CLI build instructions, native record/replay APIs, and supported measurement scopes. The analyzers use lexical source facts. Verify any configuration, generated types, re-exports, and dependencies that require Cargo or compiler resolution.
