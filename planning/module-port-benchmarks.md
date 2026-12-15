# Module port benchmark log

Measurements are Windows x64, 2026-12-16, local release-compatible source
trees. Workloads are intentionally small deterministic smoke workloads; they
are not a substitute for the platform release matrix.

| Module | Workload | Tigr result | Rust/Go reference | Notes |
| --- | --- | ---: | ---: | --- |
| `tigr_sse` | parse 100,000 identical SSE events | 7,583 events/s | Go `tmaxmax/go-sse`: 347,441 events/s | Tigr runtime/parser hotspot remains open |
| `tigr_lz4` | greedy-compress 1,000 × 4 KiB `A` blocks | 197 blocks/s | Go `pierrec/lz4/v4`: 552,456 blocks/s | 28 blocks/s before shrinking match table to 4096 entries |

The benchmark workloads live in the module `work/` verification areas and are
not shipped in release archives. Protocol differential vectors and additional
Rust/Go throughput rows remain part of the active module-port audit.
