package main

import (
    "encoding/base64"
    "encoding/hex"
    "fmt"
)

func main() {
    auth := base64.StdEncoding.EncodeToString([]byte{0, 'u', 's', 'e', 'r', 0, 'p', 'a', 's', 's'})
    a := []byte("AUTH PLAIN " + auth + "\r\n")
    d := []byte("hello\r\n..secret\r\nbye\r\n.\r\n")
    fmt.Printf("auth_plain=%s\n", hex.EncodeToString(a))
    fmt.Printf("data_body=%s\n", hex.EncodeToString(d))
}
