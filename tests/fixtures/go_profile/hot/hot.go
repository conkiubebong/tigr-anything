package hot

//go:noinline
func Mix(rounds int, n uint64) uint64 {
	for i := 0; i < rounds; i++ {
		n ^= n << 13
		n ^= n >> 7
		n ^= n << 17
	}
	return n
}

//go:noinline
func Work(rounds int) uint64 {
	return Mix(rounds, 17)
}
