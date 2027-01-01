from pkg import base


def low(value: int) -> int:
    return base.clamp(value, 1)
