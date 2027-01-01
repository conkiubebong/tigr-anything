import math

LIMIT = 3


def float_value(x: int) -> int:
    return x / 2


def power(x: int) -> int:
    return x ** 2


def huge() -> int:
    return 9223372036854775808


def unannotated(x) -> int:
    return x


def dictionary(x: str) -> int:
    d = {}
    return len(x)


def upper(x: str) -> str:
    return x.upper()


def strip(x: str) -> str:
    return x.strip()


def split_space(x: str) -> int:
    parts = x.split()
    return len(parts)


def empty_count(x: str, y: str) -> int:
    return x.count(y)


def sliced_literal(x: str) -> str:
    return x.replace("ab"[0:0], "-")


def parameter_mutation(xs: list[int]) -> int:
    xs.append(1)
    return len(xs)


def alias(n: int) -> int:
    a: list[int] = [n]
    b = a
    return len(b)


def give_back(xs: list[int]) -> list[int]:
    return xs


def temporary(xs: list[int]) -> int:
    return len(xs[1:])


def changed_while_iterated(n: int) -> int:
    a: list[int] = [n]
    for v in a:
        a.append(v)
    return n


def loop_variable_after(n: int) -> int:
    for i in range(n):
        pass
    return i


def maybe_unassigned(n: int) -> int:
    if n > 0:
        x = 1
    return x


def falls_off(n: int) -> int:
    if n > 0:
        return 1


def global_read(n: int) -> int:
    return n + LIMIT


def operand_or(a: int, b: int) -> int:
    return a or b


def dynamic_shift(a: int, b: int) -> int:
    return a >> b


def chain_in(a: int, b: int) -> bool:
    xs: list[int] = [b]
    return a < b in xs


def keyword(a: int) -> int:
    return min(a, 1, 2)


def prints(a: int) -> int:
    print(a)
    return a


def uses_unresolved(a: int) -> int:
    return power(a)


@staticmethod
def decorated(a: int) -> int:
    return a


class Thing:
    def method(self) -> int:
        return 1


def still_fine(a: int) -> int:
    return a + 1
