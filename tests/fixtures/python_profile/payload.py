"""CPU-only workload functions with a predictable top hotspot."""


def hot_loop(limit: int) -> int:
    total = 0
    for number in range(limit):
        total += (number % 37) * (number % 11)
    return total


def cold_loop(limit: int) -> int:
    total = 0
    for number in range(limit):
        total += number
    return total


def recursive(value: int) -> int:
    if value < 2:
        return value
    return recursive(value - 1) + recursive(value - 2)
