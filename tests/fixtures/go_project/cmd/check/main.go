package main

import (
	"fmt"

	"example.test/ledger/internal/ffi"
)

func main() { fmt.Println(ffi.WordSize()) }
