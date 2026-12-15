# NTP differential fixture

The fixed four-timestamp case follows the exported timestamp model and the
`offset`/`rtt` formulas in Go [`beevik/ntp` v1.6.0](https://github.com/beevik/ntp)
(BSD-2-Clause), sourced from `ntp.go`. It is deliberately offline: no DNS,
UDP or external time server is used.

For `t1=100s`, `t2=110s`, `t3=120s`, `t4=130s`, both implementations produce
clock offset `0s` and round-trip delay `20s`.
