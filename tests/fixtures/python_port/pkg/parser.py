from .codec import (
    trim as normalize,
)


def parse(value: str) -> str:
    return normalize(value)
