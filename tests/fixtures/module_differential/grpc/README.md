# gRPC differential fixture

This offline fixture uses the gRPC wire record format implemented by Go
[`grpc-go`](https://github.com/grpc/grpc-go) (Apache-2.0) and Rust `tonic`
(MIT): one compression flag byte, a big-endian uint32 message length, and the
payload. It does not open HTTP/2 or send a request.
