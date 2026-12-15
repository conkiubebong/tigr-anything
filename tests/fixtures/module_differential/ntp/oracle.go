package main

import (
    "fmt"
    "time"
)

func main() {
    t1 := time.Unix(100, 0)
    t2 := time.Unix(110, 0)
    t3 := time.Unix(120, 0)
    t4 := time.Unix(130, 0)
    offset := (t2.Sub(t1) + t3.Sub(t4)) / 2
    rtt := t4.Sub(t1) - t3.Sub(t2)
    if rtt < 0 { rtt = 0 }
    fmt.Printf("offset=%s rtt=%s\n", offset, rtt)
}
