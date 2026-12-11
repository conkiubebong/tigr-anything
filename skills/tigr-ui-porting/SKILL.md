---
name: tigr-ui-porting
description: Checklist and rules for porting a UI application to Tigr. Use when porting screens, panels, windows, or a full GUI app — covers status gates, wiring verification, native build requirement, screenshot comparison, and wave checklist.
---

# UI Application Porting

The original **running** application is the reference — not its source code, not unit tests.
**A component that exists but is never rendered is not ported.**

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
rg -n "component_name" -g "window_windows.tg" -g "app_main.tg" .

# Is it called from the render loop?
rg -n "app_iterate|app_draw|component_frame" -g "*.tg" .
```

An import alone is not WIRED. A call in unreachable code is not WIRED.

## Native build rule

GUI apps using `@extern("C", dll="...")` **must** be verified with a native build — the interpreter (`daomai run`) does not support Win32/platform FFI:

```powershell
daomai build app_main.tg --target=windows @paths -o out/app_main.exe
# or project helper:
.\b.ps1 app_main -Run
```

Interpreter tests are valid for pure logic only. A passing interpreter test does not verify window creation, rendering, or input handling.

## Screenshot comparison

Keep one reference screenshot of the original app per major view. After each wave:
1. Build and launch the native exe.
2. Reproduce the same app state as the reference screenshot.
3. Capture the Tigr port screenshot.
4. Compare side-by-side: all panels present, button positions, sliders, tabs, context menus.
5. Record gaps in `work/port-gaps.md` (gitignored). Resolve all gaps before closing the wave.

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

## Common mistakes

| Mistake | Root cause | Prevention |
|---|---|---|
| Component ported but invisible | Only tested in isolation, never called from render loop | Trace execution chain; require WIRED + VERIFIED before DONE |
| Unit tests pass → declared done | Tests validate logic, not production integration | Build native + screenshot comparison required |
| Wiring deferred to next wave | Integration treated as optional | Implementation and integration must be in the same wave |
| Simulator passes, real device skipped | Mock data easier than real device | Verify both; note real-device gaps explicitly |
| Import present but component not rendered | Static reference ≠ runtime execution | Inspect render loop body, not just imports |
| Previous features broken | Each wave tested in isolation | Run production smoke test after every wave |

**Example — DaoMaiViewPhone FnPanel (Wave G failure):**
`fnpanel.tg` ported, 69/69 unit tests passed, wave marked DONE.
Result: right-side control panel completely absent in running app.
Cause: `window_windows.tg` never imported or called `fnpanel.tg`.
Fix: add import + render call + layout region + state init + re-verify screenshot.
