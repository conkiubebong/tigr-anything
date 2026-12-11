"""Original contract for the in-process signed integer bridge fixture."""

LIMIT = 1000000
SMALLEST = -(1 << 63)


def scaled(value: int, /, factor: int = 3, *, bias: int = 2) -> int:
    if abs(value) > LIMIT or abs(factor) > LIMIT or abs(bias) > LIMIT:
        raise OverflowError("limit exceeded")
    return value * factor + bias


def checked_divide(value: int, divisor: int = 1) -> int:
    if divisor == 0:
        raise ZeroDivisionError("chia cho 0 🐯\x00")
    if value == SMALLEST and divisor == -1:
        raise OverflowError("division does not fit")
    return value // divisor


def identity(value: int) -> int:
    return value


def combine(a: int, b: int, c: int, d: int) -> int:
    if any(abs(value) > LIMIT for value in (a, b, c, d)):
        raise ValueError("outside supported interval")
    return a + 2 * b + 3 * c + 4 * d


def zero() -> int:
    return 0
