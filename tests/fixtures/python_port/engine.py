"""Higher-level computation with several local inputs."""

import core as arithmetic, cycle_a
from pkg import (
    parser as tags,
)


def run(value: int) -> int:
    total = arithmetic.sum_range(value)
    if tags.parse("test"):
        total += cycle_a.seed(value)
    return total
