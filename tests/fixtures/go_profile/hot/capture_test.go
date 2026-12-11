package hot

import (
	"os"
	"testing"
	"time"
)

func TestProfileDelay(t *testing.T) {
	marker := os.Getenv("TIGR_GO_PROFILE_TEST_MARKER")
	if marker == "" {
		t.Skip("profile timeout fixture is disabled")
	}
	if err := os.WriteFile(marker+".started", []byte("started"), 0600); err != nil {
		t.Fatal(err)
	}
	time.Sleep(5 * time.Second)
	if err := os.WriteFile(marker+".finished", []byte("finished"), 0600); err != nil {
		t.Fatal(err)
	}
}
