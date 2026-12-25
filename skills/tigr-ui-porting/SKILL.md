---
name: tigr-ui-porting
description: Checklist and rules for porting a UI application to Tigr. Use when porting screens, panels, windows, or a full GUI app — covers status gates, wiring verification, native build requirement, screenshot comparison, and wave checklist.
---

# UI Application Porting

The original **running** application is the reference — not its source code, not unit tests.
**A component that exists but is never rendered is not ported.**

When a DaomaiUI debug build exposes the UI Inspector/MCP adapter, use the
`tigr-anything` workflow alongside this checklist. It provides structured tree
dumps, click-picking, highlight overlays, screenshots, layout/style comparison,
event replay, and bounded stress tests. MCP evidence supplements the gates below;
it does not replace the native build and screenshot requirement.

## Completion status

Use these states in order. Do not skip or conflate them:

| Status | Meaning |
|---|---|
| PORTED | Tigr source file exists |
| TESTED | Isolated unit tests pass |
| WIRED | Imported and called from production main window |
| BUILT | Native executable builds successfully |
| VERIFIED | Visible and correct in the running app, screenshot matches original |
| DONE | All applicable gates above pass |

## Execution chain — trace every component

Each component must be reachable through:

`Entry point → Main window → Initialization → Render loop → Event handling → State update`

Verify with grep, then confirm at runtime:

```powershell
# Is it imported in the main window?
rg -n "component_name" -g "window_windows.tg" -g "main.tg" .

# Is it called from the render loop?
rg -n "app_iterate|app_draw|component_frame" -g "*.tg" .
```

An import alone is not WIRED. A call in unreachable code is not WIRED.

This is a faithful reproduction task, not a redesign. The original running
application is the single source of truth — not the current Tigr implementation,
not what "looks close enough". Do not simplify the layout, approximate geometry,
invent new visual styles, or add containers/margins/borders/panels that do not
exist in the original.

For a browser-based source, use the [Web → DaoMaiUI workflow](../framework-to-daomaiui/references/web-to-daomaiui.md) to capture comparable fixtures, viewports and input sequences.

## Extract the design system before touching code

For a new application with no original to copy, pick a visual style with the
`tigr-ui-styles` skill first (palette, radius, light/dark, preview montage).
For a port, the original's real values always win over a preset.

Before writing or changing any Tigr UI code, read the original source (and, where
possible, inspect the live running original) and extract exact values — do not
eyeball them from a screenshot when the source has the real number:

- Window/panel dimensions, min/max sizes, positioning, borders, transparency.
- Layout hierarchy and parent-child nesting.
- Margins, padding, spacing, alignment.
- Font family, size, weight, line height.
- Colors (background/foreground/accent), opacity, gradients.
- Stroke widths, corner radii, shadows.
- Icons/images/textures and their scaling behavior.
- Hover/pressed/focused/selected/disabled states for every interactive widget.
- Scrolling, clipping, layering, overlay/popup positioning, DPI scaling.

Reuse original assets/fonts where available and license-permitted.

## Map the layout engine, don't eyeball it

Every immediate-mode UI framework (egui, Dear ImGui, etc.) has named layout
primitives with specific semantics — e.g. egui's `CentralPanel`, `SidePanel`,
`TopBottomPanel`, `Area`, `Grid`, `ScrollArea`, `allocate_ui`, `available_size`,
`min_rect`/`max_rect`, `Sense`/`Response`, `Style`/`Spacing`/`Visuals`. Identify
which primitive the original uses for each region and reproduce its sizing,
clipping, and interaction semantics in the DaoMaiUI equivalent — do not replace a
dynamic/flex layout with arbitrary fixed coordinates that happen to look right at
one window size.

Keep a mapping table (original component/file → Tigr file) in `work/port-gaps.md`
or similar; update it as components are ported so coverage gaps are visible.

## Complete inventory before porting

Before starting a wave, recursively inventory the original: entry points,
windows/subwindows, UI components, layout containers, event handlers, state,
business logic, platform/native calls, background workers, config files, fonts,
icons, images/textures, embedded resources, localization strings. Build a
source-to-target mapping (original file/symbol → Tigr file/symbol) — every
original component gets either a target implementation or an explicitly
documented unresolved gap in `work/port-gaps.md`. Never silently skip a file,
function, resource, or feature because it wasn't mentioned in the task prompt.

### Assets: icons, images, fonts

Reuse the original asset file where available and license-permitted — do not
substitute a visually-similar icon, a generic glyph, an emoji, or a system font
for one the original actually ships. For each icon/image record: origin
(vector/raster/icon-font/custom-painted), dimensions, position/anchor/offset
relative to its parent, color per interaction state (hover/pressed/selected/
disabled), and its tooltip/click action. For fonts: family, weight, size per
component, line height, and Vietnamese/Unicode glyph coverage — do not fall
back to a system font when the original font file is available in the repo.
If an asset genuinely has no equivalent yet (e.g. this repo's icon kit only
has a handful of generic glyphs, no bundled logo texture), say so explicitly as
a framework/asset gap rather than drawing a placeholder and calling it ported.

### Window/viewport fidelity

Reproduce each window's real properties, not just its content: dimensions,
min/max size, initial position, custom vs. native title bar and its exact
button set (a port must not gain or lose window-chrome buttons the original
doesn't have — verify against the source, don't assume minimize/maximize
exist just because that's conventional), borderless/frameless/transparency,
always-on-top, multi-monitor positioning, and modal/popup/child-window
behavior. Grep the original for its window-creation call (e.g.
`with_decorations(false)`) to know exactly what chrome it has before adding or
removing any title-bar control in the port.

## Fix framework gaps at the framework level

When DaoMaiUI cannot reproduce something the original framework does (a layout
calculation, text measurement, clipping, DPI scaling, z-order, hit testing), fix
or extend DaoMaiUI itself. Do not compensate with per-application magic-number
offsets, duplicated one-off widgets, or other app-specific hacks — that produces
a second, divergent implementation of the same primitive and the gap resurfaces
in the next screen that needs it. Keep one canonical implementation per UI
primitive.

## Full interaction and state chain, not just the visible pixel

For every interactive element, trace and reproduce the whole chain, not just
how it looks:

`Input event → hit test → widget state → event handler → business logic → state update → UI refresh`

A visually correct button that doesn't execute its original action is not
ported. Never substitute a real handler with a placeholder, a log line, or a
mock response — if the backing logic isn't ported yet, say so in
`work/port-gaps.md` instead of wiring the button to nothing. Likewise preserve
the original's state model (default values, selected device/tab/item,
expanded/collapsed sections, scroll position, filters, persisted settings) —
don't replace dynamic production state with a static or simulated value.

## Track parity per component, not per file

For any non-trivial component, keep a short manifest entry (in
`work/port-gaps.md` or a sibling table) with: original source file/symbol,
target file/symbol, original vs. target geometry/font/color where it matters,
and separate PASS/FAIL for visual parity and functional parity. Use actual
measured values (from source or a real screenshot), never invented reference
numbers. This is what turns "I ported the FnPanel" into something checkable —
the table in the FnPanel example below is exactly this kind of manifest, built
after the fact to catch what two earlier "DONE" calls missed.

## Native build rule

GUI apps using `@extern("C", dll="...")` **must** be verified with a native build — the interpreter (`daomai run`) does not support Win32/platform FFI:

```powershell
daomai build main.tg --target=windows @paths -o work/app.exe
# or project helper:
.\work\app.exe
```

Interpreter tests are valid for pure logic only. A passing interpreter test does not verify window creation, rendering, or input handling.

## `daomai graph` and tigr-anything tools do not verify visual parity

`daomai graph` only prints the module/import dependency graph — it catches a component
that's never imported anywhere, not one that's imported and rendered wrong or empty.
tigr-anything's `analyze_rust`/`analyze_go`/`diff_recordings`/`diff_library_recordings`
compare **recorded input/output behavior** (function results, data flow) against the
original — they verify logic correctness, not that the UI draws the same pixels, the
same layout, the same labels, or that a widget is wired to the right component at all.

Concretely seen in this project: FnPanel passed selftest 47/47 and had a correct
dependency graph while its region rendered nothing (no `begin_scroll`), and later a
grid/tab/slider/tag-list section was ported into the wrong file entirely (fnpanel.tg
instead of the separate ControlPanel/cpanel.rs) — neither tool flagged either problem.
**None of these tools are a substitute for the screenshot comparison below.** Treat a
clean `daomai graph` + passing tigr-anything diff as "logic is wired and correct", not
as "looks right" — only a real screenshot against the running original app proves that.

## Screenshot comparison

Before and after the screenshot steps below, collect MCP evidence for the same
state when available: `ui.inspect_tree`, `ui.pick`, `ui.inspect_node`, and
`ui.screenshot`. Use `ui.compare_layout`/`ui.compare_style` or compare the
recorded fields for bounds, hierarchy, computed style, clipping, layer, and
interaction state. Use `ui.highlight` only while investigating and clear the
overlay before the final screenshot. For interactive waves, replay the source
workflow and the port, capture `ui.watch_events`, then run a bounded stress
scenario with a fixed seed/timeout. Record failures and the smallest
reproduction in `work/port-gaps.md`.

Keep one reference screenshot of the original app per major view. After each wave,
**and after any change that touches wiring, a toggle, or a render function**
(not just at wave close — selftest passing is not a substitute, see Common
mistakes below):
1. Build and launch the native exe.
2. Reproduce the same app state as the reference screenshot (click/select/toggle
   the exact same interaction).
3. Capture the Tigr port screenshot — on Windows, PowerShell can do this without
   any extra tooling:
   ```powershell
   Add-Type -AssemblyName System.Windows.Forms,System.Drawing
   $proc = Get-Process -Id <pid>   # or Start-Process -PassThru | select -Expand Id
   $hwnd = $proc.MainWindowHandle
   Add-Type @"
   using System; using System.Runtime.InteropServices;
   public class W { [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r); }
   public struct RECT { public int Left, Top, Right, Bottom; }
   "@
   $r = New-Object RECT; [W]::GetWindowRect($hwnd, [ref]$r) | Out-Null
   $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
   $bmp = New-Object System.Drawing.Bitmap $w, $h
   $g = [System.Drawing.Graphics]::FromImage($bmp)
   $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
   $bmp.Save("$env:TEMP\shot.png", [System.Drawing.Imaging.ImageFormat]::Png)
   ```
   To drive a click/toggle first (real mouse injection, not a posted message —
   it must exercise the same code path a user would), use `SetCursorPos` +
   `mouse_event` (`0x0002`/`0x0004` = left down/up) from `user32.dll` the same way.
4. **Actually look at the captured image.** Compare side-by-side: all panels
   present, button positions, sliders, tabs, context menus — and that regions
   which should have visible content (not just an empty background) do. Compare
   geometry, position, dimensions, colors, typography, spacing and alignment
   independently, not just "overall looks similar". Use identical window
   dimensions, resolution, DPI, font, theme, device state and selected controls
   on both sides — a mismatched window size invalidates the comparison.
5. Where practical, generate a pixel-difference/overlay image (even a quick
   `ImageMagick compare` or manual overlay in an image editor) to catch
   small offsets a side-by-side glance misses. Exclude only genuinely
   nondeterministic regions (live phone video/decoded frames) from the diff —
   never exclude a missing or wrong UI component from the comparison.
6. Record gaps in `work/port-gaps.md` (gitignored). Resolve all gaps before closing the wave.
   Do not accept an approximate screenshot as proof of visual parity, and do not
   mark a screen DONE/VERIFIED without runtime screenshot evidence — mark it
   BLOCKED or UNVERIFIED instead if a real build/screenshot could not be taken.

## Central UI test layout and DaomaiUI MCP

Keep UI interaction cases out of implementation trees. Use this layout:

```text
test/ui/
└── <feature-name>/
    ├── test_<case>.tg
    └── README.md              # optional: fixture/state and expected dump
work/ui-tests/<feature-name>/  # ignored screenshots, trees, logs and binaries
```

- Each `.tg` case is runnable with `daomai run`; it must exercise the native app or
  an explicitly named native test harness, not only call a pure helper.
- Reproduce the real interaction (`ui.click`, touch, key, drag or the native
  input equivalent), wait for the render/update boundary, then dump the bounded
  inspector tree/accessibility tree and screenshot. Assert both the state change
  and the visible result.
- The native DaomaiUI MCP may expose read-only `ui.inspect_tree`,
  `ui.accessibility_tree` and `ui.screenshot`; the Web bridge additionally exposes
  `ui.click`/`ui.scenario`. Do not claim native `ui.click` evidence when the
  connected server only provides read-only tools; use real native input injection
  and record the capability set.
- Keep test fixtures and output under `test/` and ignored `work/` respectively;
  never create ad-hoc test files beside production `.tg` modules.

## Runtime performance parity

A faithful port also preserves runtime behavior, not just appearance. Where
practical, compare the original and the port under the same workload: frame
time/FPS, input responsiveness, CPU/GPU/memory use, and (for this project)
device-wall rendering/decoding throughput. Optimize actual application
execution, not compiler build time or interpreter startup time — and never trade
visual correctness or missing functionality for a better benchmark number.

## Wave completion checklist

- [ ] Original components (Rust/Go/Python) inspected.
- [ ] All in-scope components are PORTED + TESTED.
- [ ] Main window imports each new component.
- [ ] Each component initialized in app setup, called from render loop.
- [ ] No simulator-only or test-only integration.
- [ ] Native build succeeds; exact build command recorded.
- [ ] Native exe launched; components visibly rendered.
- [ ] Screenshot vs original: all panels, controls, and interactions match.
- [ ] Previously completed features regression-tested.
- [ ] `work/port-gaps.md` has zero OPEN items.
- [ ] No temp files, notes, or diagnostics committed to git.
- [ ] Design system values (dimensions, fonts, colors, spacing) extracted from
      original source, not estimated from a screenshot.
- [ ] Layout primitive used by the original (panel/area/grid/scroll semantics)
      identified and matched, not replaced by fixed coordinates.
- [ ] Any DaoMaiUI framework gap found was fixed in DaoMaiUI, not hacked around
      per-application.
- [ ] Runtime performance checked against the original under equivalent load
      (not just build/startup time).
- [ ] Every icon/image/font used by the component is the original asset (or an
      explicitly documented, license-checked gap) — not a substituted glyph.
- [ ] Window chrome (title bar buttons, borderless/transparency/always-on-top)
      matches what the original source actually creates.
- [ ] Every button/control's event chain reaches real business logic, not a
      placeholder, log line, or mock response.
- [ ] Original state model (selection, scroll position, filters, persisted
      settings) is live, not a static/simulated stand-in.

## Completion report format

When reporting a wave or component as done, state verified facts, not an
estimate: what was inspected, what was ported, what was verified by an actual
build + screenshot (or explicitly marked BLOCKED/UNVERIFIED if a real build or
screenshot could not be taken), remaining gaps with their reason, and the exact
files touched. Don't report full completion unless every applicable checklist
item above was actually checked — "looks done" and "selftest passes" are not
completion evidence on their own.

## Non-negotiable rules

Never: redesign: approximate geometry when the exact value is available:
invent a UI element the original doesn't have: substitute an original icon or
asset without a documented reason: simplify a layout: skip an interaction
state: omit the business logic behind a control: wire a control to a fake/mock
handler: leave a ported component disconnected from the production render
path: treat simulator-only execution as production verification: hide a
framework defect with an app-specific hack: trade visual fidelity for a better
benchmark number: or claim a component is DONE without runtime (build +
screenshot) evidence.

## Common mistakes

| Mistake | Root cause | Prevention |
|---|---|---|
| Component ported but invisible | Only tested in isolation, never called from render loop | Trace execution chain; require WIRED + VERIFIED before DONE |
| Unit tests pass → declared done | Tests validate logic, not production integration | Build native + screenshot comparison required |
| Wiring deferred to next wave | Integration treated as optional | Implementation and integration must be in the same wave |
| Simulator passes, real device skipped | Mock data easier than real device | Verify both; note real-device gaps explicitly |
| Import present but component not rendered | Static reference ≠ runtime execution | Inspect render loop body, not just imports |
| Previous features broken | Each wave tested in isolation | Run production smoke test after every wave |
| "Wired" call added, selftest passes, but nothing actually draws | Selftest only asserts open/close or toggle-state logic (a bool flipped, a dialog id set) — it never asserts that pixels were painted. A render function can also early-return with no output when its data source (e.g. an empty list from a stub backend) is empty, instead of still drawing its frame/header | **A passing selftest is never sufficient proof of VERIFIED.** After every "fix the wiring" change, launch the real exe, drive the exact interaction (click/toggle/select), and take an actual screenshot (PowerShell `GetWindowRect` + `CopyFromScreen`, or equivalent) — confirm by looking at the pixels that content appears, not just that a button label or a counter changed. Also check the render function itself: it must draw a visible frame/header/placeholder even when its backing data is empty, the same way other always-visible regions (e.g. a "no stream yet" placeholder) do. |
| Two divergent implementations of "the same" component | Each screen/view was ported independently without checking whether the original shares one widget across contexts | Before porting a component that looks similar in two screens, check the original source for a single shared function/struct used in both places (e.g. `grep` the original for the widget name across all its call sites). If the original shares it, the port must too — do not let one context quietly get a simplified rewrite. |

**Example — DaoMaiViewPhone FnPanel (Wave G failure):**
`fnpanel.tg` ported, 69/69 unit tests passed, wave marked DONE.
Result: right-side control panel completely absent in running app.
Cause: `window_windows.tg` never imported or called `fnpanel.tg`.
Fix: add import + render call + layout region + state init + re-verify screenshot.

**Example — same FnPanel, round 2 (toggle wired, still invisible):**
A later pass added the import, the render call, and a "Show/Hide control panel"
toggle button; `--selftest` passed 47/47 (dialog open/close assertions, no
pixel check). The project owner then launched the real exe, clicked the
toggle (button label correctly flipped to "Hide control panel"), and screenshotted
the window: the panel region was still empty black, no frame, no rows, no
buttons. Root cause under investigation was the render function likely
early-returning when its app-list backend (a stub) returned an empty list,
instead of still drawing its header/frame. Lesson: wiring a toggle and
passing selftest is still not VERIFIED — only a real screenshot is.

**Example — DaoMaiViewPhone single-device control panel (divergent widget):**
The port grew two unrelated control panels: `fnpanel.tg`'s full-featured
`render_fn_panel` (apps, wifi/reboot/console, daomaiui-based) wired into the
multi-device grid window, and a separate hand-painted 6-button
`single_panel()` (`ui.paint_rrect`/`paint_text`, no daomaiui) wired into the
single-device window — written as if the original intentionally scaled the
panel down for the smaller window. Reading the original Rust source
(`ui/large.rs`) showed both its grid-focus branch and its single-device
(`is_sd`) branch call the exact same `fnpanel::functions_panel`, differing
only in placement (docked vs. overlay-over-the-device-image), never in
content. The simplified single-device panel was an unjustified deviation,
not a deliberate original design choice — found only by grepping the
original source for every call site of the shared widget.

**Example — Control Zoom must own the scrcpy tier path:**
The Windows Tigr port initially changed only `large_idx`, so the large picture
grew on the desktop while the scrcpy encoder stayed at its launch
`max_size/max_fps`. The Rust path is `LargeViewerGuard → Device::large_open /
apply_tier → TYPE_CHANGE_VIDEO_SETTINGS`; a UI-only size change is not a port.
Keep tier state beside the live socket, serialize type-100/102 packets through
the same single writer as touch/key input, snapshot the socket and reconnect
generation, and retry settings deferred until the first media packet. A zoom
selftest is insufficient until a native build and an observed control packet
prove the encoder path is live; never write control bytes directly from the UI
or use `wm size` as a substitute for scrcpy tier settings.

**Example — edge controls need inverse geometry and hit-test parity:**
When a control is positioned by a persisted fractional edge coordinate, port both
the forward and inverse geometry. A button that draws at the saved position but
still hit-tests its old corner is not equivalent. Drag state must be visible
while moving and committed only on release; adjacent SpeedUD badges must share
the same edge layout and disappear with the zoom-hidden preference. Build the
real Windows target after adding these helpers because a selftest that only
checks `large` state will not catch a stale or overlapping hit box.

**Example — Device Control actions need one boundary per function:**
The Rust Device Control panel contains many independent actions. Porting several
rows into one large Windows handler makes missing dialogs and stale hit-tests
hard to isolate. Give each action its own `.tg` adapter and focused test, then
keep the platform panel responsible only for import, state ownership, and modal
dispatch. A passing native build of the panel is not evidence that every row
opens; test each action's open/close/error path separately and record physical
ADB behavior as a distinct gate.
