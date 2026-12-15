# LZ4 differential fixture

Rust `lz4_flex` 0.11.7 (MIT) compressed 512 `A` bytes with its raw block
encoder. The resulting raw block is kept in `expected.txt` and is decoded by
`tigr_lz4` in `tests/test_lz4.tg`.

The decoded output matched all 512 bytes. Compression byte streams are not
required to be identical because LZ4 match-finder choices may differ; the
interoperability invariant is decompression equality.
