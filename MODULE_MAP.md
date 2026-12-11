# Module map

Distribution `tigr-anything`, public import `anything`.

| Owner | Public API | Imports |
| --- | --- | --- |
| `anything/__init__.tg` | Compatibility exports and CLI workflow exports | `.cases`, `.comparison`, `.project`, `.recording`, `.replay` |
| `anything/cases.tg` | `Capture`, `CliCase` | None |
| `anything/comparison.tg` | `Difference`, `first_difference`, `compare_result` | None |
| `anything/project.tg` | `CliPlan`, `plan_cli` | Built-in `fs` |
| `anything/recording.tg` | `read_recording`, `write_recording` | Built-in `fs`, `.cases` |
| `anything/replay.tg` | `CaseMismatch`, `compare_suite` | `.cases`, `.comparison` |

The byte comparison has no filesystem or process dependency. The recording module owns the on-disk format. The replay module validates and compares captures from the original and the candidate.
