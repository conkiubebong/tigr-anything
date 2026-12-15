# WireGuard differential fixture

The Go oracle uses `golang.org/x/crypto/blake2s` (the primitive used by the
MIT-licensed `wireguard-go` implementation) and the WireGuard message layout
from [`wireguard-go`](https://github.com/WireGuard/wireguard-go) and
BSD-3-Clause [`boringtun`](https://github.com/cloudflare/boringtun).

It checks the BLAKE2s empty-message vector and initiation fixed length/header
invariants offline. No private key or network endpoint is used.
