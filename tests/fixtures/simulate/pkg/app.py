from pkg import left
from pkg import right


def run(value: int) -> int:
    return left.low(value) + right.high(value)
