---
name: tigr-anything
description: Plan a port of a library or application to standalone Tigr, inspect Rust, Go and Python sources, and check the candidate against recorded original behavior. Use when the requested deliverable is a Tigr port or verified migration plan.
---

# Tigr Anything

The toolkit root is two folders above this skill's folder. Its `bin/` holds the `tigr-anything` CLI (`tigr-anything.exe` on Windows); call it by full path when the steps below say `tigr-anything`. An installed toolkit also has `bin/tigr-unit` (`tigr-unit.cmd` on Windows) and its own compiler in `daomai/`. When the root is a source checkout, run `python adapters/python/tigr_unit.py` in place of `tigr-unit` and build the CLI as the README describes.

1. Identify the original's public boundary and obtain repeatable behavior observations. For a closed-source original, look for a license-compatible open-source implementation of the same feature and check the required behavior before using it as a source.
2. For a Rust crate, run `tigr-anything analyze-rust PROJECT_ROOT [ENTRY.rs]`. Port dependencies in wave order, group cycles together, and inspect unresolved paths and review notes before trusting the order. Use an explicit entry for a nonstandard Cargo target. For Python, run `tigr-anything analyze-python PROJECT_ROOT [--source-root DIR] [--entry FILE]... FILE...` with the source inventory. Check its recognized entries, external imports and test references. For Go, use `tigr-anything analyze-go PROJECT_ROOT --target GOOS GOARCH FILE...` with an explicit inventory. Supply additional tags with `--tag`, including applicable version and feature tags. Review excluded files, unresolved module imports and build constraints against the original package loader.
3. Write the implementation in Tigr. Test that the consumer runs independently with the original implementation and its runtime absent. Keep the original as a verification oracle.
4. For a library, call the Tigr API via its import and compare exact results, errors, supported post-call arguments and observed output. For signed-integer library calls, use a TAU1 native harness and `record-library` to save a stable suite. Run `verify-library` against the saved reference, or use `diff-library` for two completed suites. For CLI ports, use the native CLI to `record` the original, `replay` the candidate, and `gate` the pair against the saved reference. When both recordings already exist, `diff` compares them directly. Exit 1 signals a mismatch or measured regression. Exit 2 signals an incomplete check.
5. When choosing a Python hotspot, use the native CLI `profile-python` with a fresh stats path, the static file inventory, and a representative workload. If a `.pstats` file already exists, use MCP `rank_python_profile` with the same inventory. Use `candidates` to prioritize investigation. Check behavior before accepting a performance result. Choose a representative workload, compare on the same host with declared build settings, and report measured counters and their scope. Keep correctness and safety guarantees intact.

To replace one Python, Go or Rust function inside an application, run `tigr-unit` in this order: `bridge MODULE FUNCTION`, `record UNIT`, write `port.tg`, `diff UNIT`, `gate UNIT`, then `enable UNIT` (`disable UNIT` reverts). Never call a port done before `gate` passes. `bridge` takes a `.py`, `.go` or `.rs` file. `record` runs the real code, so work on a copy if it has side effects; if it needs the application's packages, run `adapters/python/tigr_unit.py` with the application's own Python. Generated inputs are random: pass `record --inputs FILE` (one JSON argument array per line) with values that reach the function's real cases. Use DaoMai 0.2.4 or later, which raises library runtime faults as exceptions; raise the same exception and message as the original.

Go and Rust units take integers of any width, floats, bool, strings, slices or vectors and string-keyed maps. A returned `error` or `Err(String)` is observed as `ValueError` with the same text. Methods, generics, structs, interfaces and UI types are not supported: port those by hand and verify at a boundary you can record. The enabled port runs on Windows x64 (other builds keep the original); rebuild the program after `enable`. Go needs the `go` command (or `GO`), Rust needs `cargo` (or `CARGO`). Calls to one Rust or Go unit are serialized, so do not port a function whose speed depends on running in parallel, and measure before keeping a small one: crossing the boundary costs more than a trivial function saves.

When MCP is available, call `analyze_rust`, `analyze_go`, `analyze_python`, `diff_recordings` or `diff_library_recordings` with the equivalent paths. Use the Python tool's `groups` and `units` fields to read dependency waves and blockers programmatically. The tool response includes the report and, for comparison, a `matched` boolean.

Read `README.md` in the toolkit root (the source repository's README is the full reference) for CLI build instructions, native record/replay APIs, and supported measurement scopes. The analyzers use lexical source facts. Verify any configuration, generated types, re-exports, and dependencies that require Cargo or compiler resolution.

## UI application porting

The original **running** application is the reference — not its source code, not unit tests.
**A component that exists but is never rendered is not ported.**

### Completion status

Use these states in order. Do not skip or conflate them:

| Status | Meaning |
|---|---|
| PORTED | Tigr source file exists |
| TESTED | Isolated unit tests pass |
| WIRED | Imported and called from production main window |
| BUILT | Native executable builds successfully |
| VERIFIED | Visible and correct in the running app, screenshot matches original |
| DONE | All applicable gates above pass |

### Execution chain — trace every component

Each component must be reachable through:

`Entry point → Main window → Initialization → Render loop → Event handling → State update`

Verify with grep, then confirm at runtime:

```powershell
# Is it imported in the main window?
rg -n "fnpanel|component_name" -g "window_windows.tg" -g "app_main.tg" .

# Is it called from the render loop?
rg -n "app_iterate|app_draw|fn_panel_frame" -g "*.tg" .
```

An import alone is not WIRED. A call in unreachable code is not WIRED.

### Native build rule

GUI apps using `@extern("C", dll="...")` **must** be verified with a native build — the interpreter (`daomai run`) does not support Win32/platform FFI:

```powershell
# Build native
daomai build app_main.tg --target=windows @paths -o out/app_main.exe

# Or use the repo's helper script
.\b.ps1 app_main -Run
```

Interpreter tests remain valid for pure logic only:
```powershell
daomai run --strict tests/test_fnpanel.tg
```

A passing interpreter test does not verify window creation, rendering, or input handling.

### Screenshot comparison

Keep one reference screenshot of the original app per major view. After each wave:
1. Build and launch the native exe.
2. Reproduce the same app state as the reference screenshot.
3. Capture the Tigr screenshot (`System.Drawing.Graphics.CopyFromScreen` on Windows).
4. Compare side-by-side: check all panels present, button positions, sliders, tabs, context menus.
5. Record gaps in `work/port-gaps.md` (gitignored). Resolve all gaps before closing the wave.

### Wave completion checklist

- [ ] Original Rust/egui components inspected.
- [ ] All components in scope are PORTED + TESTED.
- [ ] Main window (`window_windows.tg` or equivalent) imports each new component.
- [ ] Each component initialized in app setup, called from render loop.
- [ ] No simulator-only or test-only integration.
- [ ] Native build succeeds; exact build command recorded.
- [ ] Native exe launched; components visibly rendered.
- [ ] Screenshot vs original: all panels, controls, and interactions match.
- [ ] Previously completed features regression-tested.
- [ ] `work/port-gaps.md` has zero OPEN items.
- [ ] No temp files, notes, or diagnostics committed to git.

### Common mistakes

| Mistake | Root cause | Prevention |
|---|---|---|
| Component ported but invisible | Only tested in isolation, never called from render loop | Trace the execution chain; require WIRED + VERIFIED before DONE |
| Unit tests pass → declared done | Tests validate logic, not production integration | Build native + screenshot comparison required |
| Wiring deferred to next wave | Integration treated as optional | Implementation and integration must be in the same wave |
| Simulator passes, real device skipped | Mock data easier than real device | Verify both; note real-device gaps explicitly |
| Import present but component not rendered | Static reference ≠ runtime execution | Inspect render loop body, not just imports |
| Previous features broken | Each wave tested in isolation | Run production smoke test after every wave |

**Example — DaoMaiViewPhone FnPanel (Wave G failure):**
`fnpanel.tg` ported, 69/69 unit tests passed, wave marked DONE.
Result: right-side control panel completely absent in running app.
Cause: `window_windows.tg` never imported or called `fnpanel.tg`.
Fix required: add import + render call + layout region + state init + re-verify screenshot.

## Project layout

Before writing Tigr source, choose a repository shape from the **tigr-repository-layout** skill (`e:\github\Tigr\skills\tigr-repository-layout\SKILL.md`). Pick the matching kind:

- **Library** — portable, no OS calls.
- **Platform module** — calls OS APIs; separate `windows/` and `linux/` subfolders.
- **Toolkit** — importable core plus `cli/` or `mcp/` entry points.
- **Application or UI** — a runnable program or widget toolkit.
- **Large application** — multiple sub-apps, layered domain, UI. Aim for 8–12 top-level folders.

For large applications (the common case when porting a full Rust or Go program), apply the large-application template from that skill. The key rules:

- All UI goes under `app/` (`app/widgets/`, `app/features/<view>/`, `app/platform/`). Never add a top-level folder for a new screen.
- All stateless domain logic goes under `core/` (`core/devices/`, `core/video/`, `core/shell/`). Workers and background tasks are part of `shell/`.
- A sub-application with its own window and entry point gets its own top-level folder.
- Private or vendored packages go in `package/` (gitignored); public installed modules go in `modules/` (gitignored).
- Porting plans, agent notes, and build output never enter git — they belong in `work/` or `planning/` (both gitignored).
