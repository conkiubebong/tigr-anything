# MQTT differential fixture

This fixture uses Rust `mqtt-protocol-core` 0.7.9 (MIT) to serialize the same
MQTT 3.1.1 CONNECT, PUBLISH and PINGREQ cases exercised by `tigr_mqtt`.
`oracle.rs` is run in a temporary Cargo project with
`mqtt-protocol-core = "0.7.9"`; `expected.txt` records the release oracle bytes.

Observed equality on 2026-12-16:

- CONNECT `tigr-client`, clean session, keep-alive 30
- PUBLISH `topic/a`, payload `[1, 2, 3]`
- PINGREQ

The Tigr output matched all three byte-for-byte.
