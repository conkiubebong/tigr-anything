from pkg import base


def high(value: int) -> int:
    return base.clamp(value, 100)
