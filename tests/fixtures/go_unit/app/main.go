// A caller that behaves the same with the Go original and with the Tigr ports.
package main

import (
	"fmt"
	"strings"
	"sync"

	"example.com/textstats"
)

func main() {
	totals := map[string]int{"a": 2}
	added, err := textstats.Tally([]string{"a", "tiếng", "😀", "q\"\\\n"}, totals)
	fmt.Println(added, err, totals)
	added, err = textstats.Tally([]string{"b", "", "c"}, totals)
	fmt.Println(added, err, totals)
	added, err = textstats.Tally(nil, map[string]int{})
	fmt.Println(added, err)
	// Invalid UTF-8 stays with the Go original.
	added, err = textstats.Tally([]string{"\xff"}, totals)
	fmt.Println(added, err, totals["\xff"])
	values := []float64{1, -2.5, 1e300}
	window := values[:2]
	fmt.Println(textstats.Scale(window, 3), values)
	fmt.Println(textstats.Scale(values, 1e10), values)

	fmt.Println(textstats.Checksum([]byte{0, 1, 255, 128}, 4294967295, 300.5))
	fmt.Println(textstats.Checksum(nil, 7, -1e30))

	var group sync.WaitGroup
	var lock sync.Mutex
	wrong := 0
	for worker := 0; worker < 16; worker++ {
		group.Add(1)
		go func(worker int) {
			defer group.Done()
			word := strings.Repeat("w", worker+1)
			for round := 0; round < 500; round++ {
				own := map[string]int{}
				added, err := textstats.Tally([]string{word, word}, own)
				if added != 1 || err != nil || own[word] != 2 {
					lock.Lock()
					wrong++
					lock.Unlock()
				}
			}
		}(worker)
	}
	group.Wait()
	fmt.Println("concurrent mistakes:", wrong)
}
