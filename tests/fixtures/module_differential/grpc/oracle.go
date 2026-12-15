package main

import (
    "encoding/binary"
    "fmt"
)

func main() {
    payload := []byte{1, 2, 3}
    frame := make([]byte, 5+len(payload))
    binary.BigEndian.PutUint32(frame[1:5], uint32(len(payload)))
    copy(frame[5:], payload)
    fmt.Printf("frame=%x\nstatus=%d\n", frame, 7)
}
