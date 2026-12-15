# Module port benchmark log

Measurements are Windows x64, 2026-12-16, local release-compatible source
trees. Workloads are intentionally small deterministic smoke workloads; they
are not a substitute for the platform release matrix.

| Module | Workload | Tigr result | Rust/Go reference | Notes |
| --- | --- | ---: | ---: | --- |
| `tigr_sse` | parse 100,000 identical SSE events | 120,478 events/s (`daomai build --release`) | Go `tmaxmax/go-sse`: 347,441 events/s | Interpreter baseline was 7,583 events/s |
| `tigr_lz4` | greedy-compress 1,000 × 4 KiB `A` blocks | 20,321 blocks/s (`daomai build --release`) | Go `pierrec/lz4/v4`: 552,456 blocks/s | Interpreter baseline 197 blocks/s; table optimization raised it from 28 |
| `tigr_noise` | complete NN handshake with fixed keys and 1-byte payload | 37 handshakes/s (`daomai build --release`) | Go `flynn/noise`: 3,015 handshakes/s | Interpreter baseline was ~0.6 handshakes/s; X25519/hash remains the hotspot |
| `tigr_mqtt` | encode 10,000 CONNECT+PUBLISH pairs | 210,725 pairs/s (`daomai build --release`) | Rust `mqtt-protocol-core` 0.7.9: 519,696 pairs/s | CONNECT/PUBLISH/PING bytes matched byte-for-byte |
| `tigr_ntp` | parse 100,000 NTP server samples | 1,143,459 parses/s (`daomai build --release`) | Go `beevik/ntp`-compatible formula: 55,560,944 parses/s | Same RFC 5905 offset/delay calculation; Go loop includes packet-field decode |
| `tigr_smtp` | AUTH PLAIN + DATA dot-stuff + multiline reply, 100,000 cycles | 66,830 cycles/s (`daomai build --release`) | Go standard-library equivalent: 2,486,286 cycles/s | Same CRLF, Base64 and dot-stuffing workload |
| `tigr_grpc` | encode/decode 100,000 8-byte records | 1,021,208 cycles/s (`daomai build --release`) | Go gRPC-record equivalent: 109,002,517 cycles/s | Same 5-byte record header and payload boundary checks |
| `tigr_wireguard` | BLAKE2s 10,000 32-byte messages | 87,912 hashes/s (`daomai build --release`) | Go `wireguard-go`/`x/crypto`: 5,882,318 hashes/s | Empty-message vector and packet-header invariants also match |

The benchmark workloads live in the module `work/` verification areas and are
not shipped in release archives. Protocol differential vectors and additional
Rust/Go throughput rows remain part of the active module-port audit.

Differential fixture coverage now includes MQTT (`mqtt-protocol-core`), LZ4
(`lz4_flex`), NTP (`beevik/ntp` formula), SMTP (RFC 4954/5321), gRPC (grpc-go
wire record) and WireGuard (`wireguard-go` BLAKE2s/header invariants), under
`tests/fixtures/module_differential/`.
