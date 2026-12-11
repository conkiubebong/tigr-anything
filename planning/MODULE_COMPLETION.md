# Completion criteria for active Tigr modules

Apply this checklist to each active distribution in the module completion goal.

- Verify the actual local and published versions and compare behavior to the source project. Record capabilities with equivalent tests, upstream capabilities still missing, supported targets and known differences.
- Add a **Capabilities** section to both `README.md` and `MODULE_MAP.md`. Name each main task and its public import or entry point in plain, searchable terms.
- In `README.md`, include the exact distribution ID and install command, supported runtime and platform requirements, a complete runnable consumer example, dependency information and verified limits.
- In `MODULE_MAP.md`, map each capability to the source owner and API. Keep declared imports and dependency edges synchronized with the package.
- Verify the published artifact from a clean consumer and retain reproducible evidence before counting the module as complete. A package layout or a release alone does not establish upstream parity.
- Keep archived distributions and empty checkouts out of the active pass according to the owner's inventory. Keep user fixtures and unrelated changes.
