"""Pure integer computations that can be checked independently.

The words 'import false_module' and 'eval(ignored)' here are text.
"""

__all__ = ["sum_range", "clamp", "bucket"]


def sum_range(limit: int) -> int:
    total = 0
    for number in range(limit):
        total += number
    return total


def clamp(value: int, lower: int, upper: int) -> int:
    if value < lower:
        return lower
    if value > upper:
        return upper
    return value


def bucket(value: int, width: int) -> int:
    if width == 0:
        raise ValueError("width")
    return value // width


def ignored_public_name(value: int) -> int:
    return value
