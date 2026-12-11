package textstats

import "errors"

// Tally adds each word to totals and returns how many words were new.
func Tally(words []string, totals map[string]int) (int, error) {
	added := 0
	for _, word := range words {
		if word == "" {
			return 0, errors.New("empty word: \"\"")
		}
		if _, seen := totals[word]; !seen {
			added++
		}
		totals[word]++
	}
	return added, nil
}

// Scale multiplies the values in place and returns their new sum.
func Scale(values []float64, factor float64) float64 {
	total := 0.0
	for i := range values {
		values[i] *= factor
		total += values[i]
	}
	return total
}

// Checksum folds the bytes into a wrapping 32-bit hash and halves the weight.
func Checksum(data []byte, seed uint32, weight float32) (uint32, error) {
	hash := seed
	for _, value := range data {
		hash = hash*31 + uint32(value)
	}
	if weight/2 > 100 {
		return hash + 1, nil
	}
	return hash, nil
}
