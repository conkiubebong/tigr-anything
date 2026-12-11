import cycle_a


def adjust(value: int) -> int:
    if value < 0:
        return cycle_a.seed(0)
    return value + 1
