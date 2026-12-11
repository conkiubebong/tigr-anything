package service

import (
	calculator "example.test/ledger/internal/\x63alc"
	"example.test/ledger/internal/platform"
	_ "example.test/ledger/internal/registry"
	. `example.test/ledger/internal/rules`
)

// import "example.test/ledger/not-real"
const example = `import "example.test/ledger/also-not-real"`

func Total(value int) int { return Apply(calculator.Double(value)) + platform.Offset() }
