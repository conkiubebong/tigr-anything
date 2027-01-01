from util import Box, leaf as step


def even(n: int) -> bool:
    return n == 0 or odd(n - 1)


def odd(n: int) -> bool:
    return n != 0 and even(n - 1)


def run(thing) -> int:
    # leaf(1) in a comment and "leaf(2)" in a string are not calls
    box: Box = Box(1)
    thing.twin()
    thing.unpack()
    missing()
    return box.unpack() + step(2) + len("leaf(3)")