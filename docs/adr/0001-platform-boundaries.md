# ADR 0001: Platform boundaries

Status: accepted (2027-01-01)

## Context

The toolkit is growing from a porting assistant into a project intelligence platform
(scan, graph, port, simulate, verify, studio). This repository already owns dependency
analysis for Rust, Go, Python and C/C++, record/replay verification, a CLI and an MCP
server. `catalog/catalog.json` already registers the released `tigr_*` modules.

## Decision

- Upgrade this repository in place. New capabilities live under `anything/`; `cli/` and
  `mcp/` stay thin front ends.
- The property graph is a separate application project, `TigrGraph`, with its own CLI
  (`tigrgraph`). This toolkit runs that executable as a child process and exchanges
  JSONL input and versioned JSON output. It does not import TigrGraph source.
  TigrGraph knows nothing about source languages.
- The universal scanner is `anything/scan/`. It walks and classifies; it does not replace
  the language analyzers in `anything/analysis/`.
- Project state lives in a per-project state directory (`.tigr-anything/` by default, or a
  caller-chosen path). Global knowledge never stores project source.
- Unsupported or partially supported input is reported as such, never skipped silently.
- Reuse `tigr_fs`, `tigr_xxhash`, `tigr_json` and `tigr_regex` before writing new code.

## Consequences

The CLI contract (commands, JSONL records, output schemas, exit codes) is the only
coupling between the two repositories, so it is versioned and tested on both sides.
`anything.analysis.graph` (SCC and waves over dense indices) stays as it is.
