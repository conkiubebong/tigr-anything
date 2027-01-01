def clamp(value: int, top: int) -> int:
    """Keep a value at or below the top. This body is what a whole-file read pays for."""
    if value > top:
        return top
    return value
