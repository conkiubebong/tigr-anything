package main

import (
    "encoding/hex"
    "fmt"
    "golang.org/x/crypto/blake2s"
)

func main() {
    digest := blake2s.Sum256(nil)
    fmt.Printf("blake2s_empty=%s\n", hex.EncodeToString(digest[:]))
    header := []byte{1, 0, 0, 0, 7, 0, 0, 0}
    fmt.Printf("initiation_length=%d\nheader=%x\n", 8+32+48+28+16+16, header)
}
