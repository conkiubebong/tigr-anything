---
name: tigr-anything
description: Plan a port of a library or application to standalone Tigr, inspect Rust, Go and Python sources, and check the candidate against recorded original behavior. Use when the requested deliverable is a Tigr port or verified migration plan.
---

# Tigr Anything

The toolkit root is two folders above this skill's folder. Its `bin/` holds the `tigr-anything` CLI (`tigr-anything.exe` on Windows); call it by full path when the steps below say `tigr-anything`. An installed toolkit also has `bin/tigr-unit` (`tigr-unit.cmd` on Windows) and its own compiler in `daomai/`. When the root is a source checkout, run `python adapters/python/tigr_unit.py` in place of `tigr-unit` and build the CLI as the README describes.

1. Identify the original's public boundary and obtain repeatable behavior observations. For a closed-source original, look for a license-compatible open-source implementation of the same feature and check the required behavior before using it as a source.
2. For a Rust crate, run `tigr-anything analyze-rust PROJECT_ROOT [ENTRY.rs]`. Port dependencies in wave order, group cycles together, and inspect unresolved paths and review notes before trusting the order. Use an explicit entry for a nonstandard Cargo target. For Python, run `tigr-anything analyze-python PROJECT_ROOT [--source-root DIR] [--entry FILE]... FILE...` with the source inventory. Check its recognized entries, external imports and test references. For Go, use `tigr-anything analyze-go PROJECT_ROOT --target GOOS GOARCH FILE...` with an explicit inventory. Supply additional tags with `--tag`, including applicable version and feature tags. Review excluded files, unresolved module imports and build constraints against the original package loader.
   If an unresolved import has no installed Tigr equivalent, hand it to
   `tigr-ecosystem-porting`: search the Tigr catalog and other Tigr GitHub
   repos first, then evaluate compatible Rust/Go implementations (or a
   documented multi-source synthesis), create/update and release the module,
   install the released package, and resume this dependency wave. Do not mark
   the application complete with a local `--path` dependency or an unresolved
   import.
3. Write the implementation in Tigr. Test that the consumer runs independently with the original implementation and its runtime absent. Keep the original as a verification oracle.
4. For a library, call the Tigr API via its import and compare exact results, errors, supported post-call arguments and observed output. For signed-integer library calls, use a TAU1 native harness and `record-library` to save a stable suite. Run `verify-library` against the saved reference, or use `diff-library` for two completed suites. For CLI ports, use the native CLI to `record` the original, `replay` the candidate, and `gate` the pair against the saved reference. When both recordings already exist, `diff` compares them directly. Exit 1 signals a mismatch or measured regression. Exit 2 signals an incomplete check.
5. When choosing a Python hotspot, use the native CLI `profile-python` with a fresh stats path, the static file inventory, and a representative workload. If a `.pstats` file already exists, use MCP `rank_python_profile` with the same inventory. Use `candidates` to prioritize investigation. Check behavior before accepting a performance result. Choose a representative workload, compare on the same host with declared build settings, and report measured counters and their scope. Keep correctness and safety guarantees intact.

To replace one Python, Go or Rust function inside an application, run `tigr-unit` in this order: `bridge MODULE FUNCTION`, `record UNIT`, write `port.tg`, `diff UNIT`, `gate UNIT`, then `enable UNIT` (`disable UNIT` reverts). Never call a port done before `gate` passes. `bridge` takes a `.py`, `.go` or `.rs` file. `record` runs the real code, so work on a copy if it has side effects; if it needs the application's packages, run `adapters/python/tigr_unit.py` with the application's own Python. Generated inputs are random: pass `record --inputs FILE` (one JSON argument array per line) with values that reach the function's real cases. Use DaoMai 0.2.4 or later, which raises library runtime faults as exceptions; raise the same exception and message as the original.

Go and Rust units take integers of any width, floats, bool, strings, slices or vectors and string-keyed maps. A returned `error` or `Err(String)` is observed as `ValueError` with the same text. Methods, generics, structs, interfaces and UI types are not supported: port those by hand and verify at a boundary you can record. The enabled port runs on Windows x64 (other builds keep the original); rebuild the program after `enable`. Go needs the `go` command (or `GO`), Rust needs `cargo` (or `CARGO`). Calls to one Rust or Go unit are serialized, so do not port a function whose speed depends on running in parallel, and measure before keeping a small one: crossing the boundary costs more than a trivial function saves.

When MCP is available, call `analyze_rust`, `analyze_go`, `analyze_python`, `diff_recordings` or `diff_library_recordings` with the equivalent paths. Use the Python tool's `groups` and `units` fields to read dependency waves and blockers programmatically. The tool response includes the report and, for comparison, a `matched` boolean.

Read `README.md` in the toolkit root (the source repository's README is the full reference) for CLI build instructions, native record/replay APIs, and supported measurement scopes. The analyzers use lexical source facts. Verify any configuration, generated types, re-exports, and dependencies that require Cargo or compiler resolution.

## UI application porting

Use the **tigr-ui-porting** skill (`skills/tigr-ui-porting/SKILL.md`): status gates (PORTED→TESTED→WIRED→BUILT→VERIFIED→DONE), execution chain grep, native build rule, screenshot comparison, wave checklist, common mistakes.

### UI-porting pitfall: evolving MCP tool lists

When a DaoMaiUI release documents compatibility aliases, do not make an
application inspector test require an exact `tools/list` count. Newer native
releases may advertise `ui.inspect_tree`, the legacy `ui_snapshot` alias, and
`ui.accessibility_tree` together. Discover the advertised array, assert the
required compatibility tool and its `readOnlyHint`, and separately reject
unknown mutating calls. Record the exact module version and transcript. A
failure such as `expected one MCP tool` can indicate a stale app test against a
newer valid module rather than a UI-port regression.

### UI-porting pitfall: diagnostic compiler and module ABI must match

An instrumented compiler may expose a useful flag such as `--profile-alloc`
while carrying an older runtime ABI. Do not attribute errors such as an
unknown runtime helper to the application port. Rebuild or install the
compiler, runtime payload, module lock, and public package set as one
versioned toolchain, record their hashes, and run a minimal module smoke test
before building the full UI. A diagnostic build that cannot compile the
unchanged baseline is not evidence for a UI or memory conclusion.

When validating a released compiler, run the test harness from the exact
source tag and lockfile used to produce that release. A later `main` branch
may add tests, runtime helpers, or ownership rules that an older compiler
cannot compile; its failures are pairing errors, not proof of a port or RAM
regression. Record both source revision and compiler package revision in the
test result.

When UI inspection or allocation tracing is enabled, treat the instrumented
binary as a separate timing profile. Inspector startup, snapshots, and debug
logging can delay the first painted view enough to trip a fixed readiness
timeout even when the uninstrumented binary passes. Run the same scenario with
and without instrumentation, record the timing budget and first-paint result,
and either provision a justified bounded budget or fix the instrumentation
overhead; never hide the timeout by dropping the scenario.

Do not use a `--mem-debug`/quarantine build's private-bytes slope as a
production leak measurement. That diagnostic mode intentionally poisons and
retains destroyed blocks so use-after-free can be detected, so a tight
allocation probe can grow the process dramatically even when normal
`HeapFree`/`free` behavior is bounded. Pair logical `alloc/free/live` counters
with a release-like build (for example `--mem-stats` without quarantine), and
label the allocator mode in every RAM report.

For Linux native replay under a private X server, validate the harness contract
before blaming the port: pass the X11/XKB roots in the wrapper's documented
order, let the wrapper append its XKB argument exactly once, and check for
stale `/tmp/.X11-unix`/Xvfb processes or sockets. A runner that exits before
the Python scenario emits output is an incomplete environment check, not a
candidate UI failure; preserve the command, exit code, and clean-environment
state, then rerun before assigning a port gap.

Before declaring visual parity, inventory the original's font and icon assets
as first-class dependencies. A generic text-letter placeholder for an icon can
keep semantic tests green while producing a large raster mismatch in headers,
tiles, menus, and quick controls. If the target framework lacks an icon-font
loader, record the gap and add/release that generic API before replacing
application icons; do not hide the missing asset behind a visual-pass claim.

### UI-porting pitfall: state/cache is part of the evidence

When a view changes its layout for device count, zoom, selection, or reconnect,
run the same case in a fresh process and after a clean rebuild. A cached view
tree, stale native process, or reused model can make a 3-device capture match
while the 120-device capture still has old panel geometry (or the reverse).
Record device count, process lifetime, build hash, and cache-clearing command
with every screenshot/MCP transcript. Verify the smallest, largest, and
reconnect states before marking a responsive view ported.

When comparing two fresh profiles, copy every source preference that changes
the visible control tree, not only tile sizes. In particular, preserve pinned
quick-button order and visibility (`panelPins`, search/speed toggles), theme,
locale, filters, and panel-collapse state. Otherwise a missing button can be
mistaken for a renderer/layout regression, and a passing 3-device capture can
hide a state mismatch. Record the preference keys and effective values in the
capture manifest.

### UI-porting pitfall: semantic parity is not raster parity

A passing self-test, inspector tree, or hit-test replay does not prove that the
pixels match the source. Feed fresh same-state captures directly to a comparator
and report dimensions, exact-pixel rate, mean/p95 channel error, and regional
error (for example Wall, large-view, and control-panel crops). If a large-view
region matches but text, icons, or a panel region does not, keep the visual gate
OPEN and inspect font/icon assets, clipping, DPI and state before changing
spacing blindly. Never reuse a stale PNG/PPM beside a newer build as evidence.

Self-test screenshot output can also be dynamic: if the test advances a video
clock, reconnects devices, or captures after a real-time settle interval, two
otherwise identical runs may contain different frame content. Label such
artifacts with the build hash, process start, capture state and elapsed time;
freeze or mask dynamic regions before using the image as a layout/raster
comparison. A changing whole-image diff is evidence of an uncontrolled test
state, not permission to tune panel spacing.

### UI-porting pitfall: capture provenance must identify the running binary

Never trust an image or MCP transcript solely because it came from an `out/`
directory. A previous build can have the same executable name while omitting
new controls, using different defaults, or carrying stale resources. Before a
visual or interaction claim, record the absolute executable path, file hash,
build commit/toolchain, process start time and the profile/state used for the
capture. Start that exact binary in a fresh process and temporary profile, then
verify the process image path (and, where available, its hash) before sending
events. If the provenance cannot be proved, discard the artifact and rerun it;
do not tune the port to match a stale executable.

### UI-porting pitfall: displayed metadata is part of UI state

Version, model, serial, connection and status strings can occupy enough pixels
to dominate a raster diff even when every widget bound is correct. Before
changing layout or typography, compare the source and port's metadata inputs
and build them from the same fixture. If a value is intentionally dynamic,
freeze it in the fixture or mask only that documented region; never replace a
real value with a hard-coded string merely to improve a screenshot score.

### UI-porting pitfall: verify font units before tuning layout

When a raster diff is concentrated in text-heavy panels, inspect the target
font loader and sizing API before changing application spacing or font sizes.
Confirm whether the API expects CSS-like pixels, points, logical units, or
device pixels, and prove where DPI scaling is applied. A correct port must
apply the conversion exactly once; a second px/pt/DPI conversion can make every
label look wrong while semantic bounds and interaction tests still pass. If
font paths, weights, sizes, and one-time scaling match the source, keep the
gate open for renderer antialiasing or state evidence instead of committing a
blind typography workaround.

### UI-porting pitfall: source version is not a released dependency

Do not pin an application to a module version merely because the local
checkout or source manifest advertises that version. Before a clean build,
resolve the public release entry, archive URL, `update.json`, and SHA-256;
download and install that archive by its public package name in an isolated
tree. If any of those disagree (for example, a tag exists but its release
asset returns 404), keep the older verified package and record the mismatch as
an OPEN release gate instead of using `--path` or a local checkout as evidence.

Check the installer’s exact asset contract as well: a raw `releases/` ZIP or
an API asset without a `sha256:` digest may be downloadable and correctly
hashed yet still be un-installable by the public CLI. Verify the canonical
repository/name/tag/ZIP URL and the API digest with a fresh `daomai install`
in an empty project before promoting the lockfile.

Repeat that check with the released compiler after an API-rate-limit response:
the CLI may fall back from GitHub Releases to raw `update.json`, and renamed
underscore/hyphen repositories can make that fallback reject an otherwise
valid manifest. Record the exact compiler version, repository alias, HTTP
route used, and final error; do not call a direct ZIP download a clean-install
pass.

Also verify the immutable tag manifest itself. A release tag may contain an
older `update.json` whose `latest` points at a newer version but whose
`versions` object does not contain that version yet. The installer must resolve
that exact version from the public `main/update.json` only after confirming the
module name, while still enforcing the canonical release URL and SHA-256. Keep
the archive-size limit above the largest published module (with a bounded
headroom); a valid 18 MB package must not fail because the client is capped at
16 MiB. A downloaded ZIP is not clean-install evidence until the same public
CLI installs it in an empty tree.

### UI-porting pitfall: physical-device smoke needs an action and stop ledger

For ADB or hardware-backed UI checks, record each endpoint's transport/state
(USB, emulator, Recovery/TWRP), whether every command was read-only, the exact
binary/profile, sample timestamps and the harness stop reason. Do not combine a
Recovery inventory probe with reboot, wipe or other mutating actions unless the
test explicitly requires them and has a rollback plan. A process exit caused by
the measurement harness stopping its child is not an application crash; classify
it separately from a native fault. A short physical smoke supplements but does
not replace the long, multi-device acceptance run.

### UI-porting pitfall: parent hitboxes can steal child events

When a panel uses a parent drag-selection region around tag chips, headers, or
other controls, verify event priority explicitly. A broad parent hitbox can
turn a child click, right-click, or double-click into selection clearing or
another parent action while the visual state still looks correct. Add native
regression cases for each nested control and confirm the child handler wins
without disabling the parent's drag behavior elsewhere.

### UI-porting pitfall: a simulator is not a live registry

A native self-test can prove layout and interaction while the production view
still reads a synthetic device list. Trace the source of every row and action
back to the live registry/session owner; then exercise device listing, metadata,
tier/quality requests, IDR requests, statistics and reconnect through the real
transport. If a port has a parallel `AppCore` or test fleet, mark the live
registry gate OPEN until those mutations reach the actual stream/encoder and
the endpoint responses are tested. A thin adapter that only copies rows or tags
is not feature parity.

Also distinguish an internal “needs IDR” counter from an IDR request that
reaches the encoder/control transport. Likewise, a UI-side tier value is not a
real tier mutation unless it updates the active stream configuration. Trace
the command queue, stable session/connection identity, reconnect replacement,
and response payload together; otherwise `/idr` or `/tiers` can look green in
tests while changing no live stream.

## Project layout

Use the **tigr-repository-layout** skill (`e:\github\Tigr\skills\tigr-repository-layout\SKILL.md`): library, platform module, toolkit, application, large application (8–12 top-level folders).
