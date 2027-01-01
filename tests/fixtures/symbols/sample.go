package sample

import (
	"fmt"
	alias "strings"
)

// func GhostComment() {}
/* func GhostBlock() {} */
var raw = `
func GhostRaw() {}
`

var literal = func(a int) int { return a }

type Stack[T any] struct {
	items []T
}

type (
	Reader interface {
		Read(p []byte) (n int, err error)
		Close() error
	}
	count int
	table [4]int
)

func (s *Stack[T]) Push(value T) {
	type local struct{ x int }
	fmt.Println(alias.ToUpper("}"), '{')
}

func Map[K comparable, V any](in map[K]V) (out []V, err error) {
	return nil, nil
}

func shape() struct{ x int } {
	return struct{ x int }{1}
}

func external(x int) int
