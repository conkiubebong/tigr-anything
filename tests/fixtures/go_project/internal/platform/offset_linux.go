//go:build linux

package platform

import "example.test/ledger/internal/rules"

func Offset() int { return rules.Apply(0) }
