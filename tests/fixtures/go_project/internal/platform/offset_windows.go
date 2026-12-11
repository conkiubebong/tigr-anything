//go:build windows

package platform

import "example.test/ledger/internal/calc"

func Offset() int { return calc.Double(1) }
