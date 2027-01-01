from pkg import util


def run(value: int) -> int:
    return util.clamp(value, 10)
