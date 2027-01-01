"""Pure functions the rule engine must port; each rule names the functions that exercise it."""


def add(a: int, b: int = 5) -> int:
    return a + b


def clamp(x: int, low: int, high: int) -> int:
    if low <= x <= high:
        return x
    elif x < low:
        return low
    else:
        return high


def literals() -> int:
    return 9223372036854775807 - (0x1F + 1_000 + 0b101 + 0o17)


def mix(a: int, b: int) -> int:
    return abs(a - b) * 3 + -a


def divide(a: int, b: int) -> int:
    return (a // b) * 1000 + a % b


def safe_divide(a: int, b: int) -> int:
    if b == 0:
        raise ValueError("zero divisor")
    return a // b


def bits(a: int, b: int) -> int:
    return ((a & b) | (a ^ 255)) + (a >> 3) + ((b & 1023) << 4)


def logic(a: int, b: int) -> bool:
    even: bool = a % 2 == 0
    return even and not b > 0 or a == b


def truthy(n: int, s: str) -> int:
    score = 0
    items: list[int] = []
    if n:
        score += 1
    if s:
        score += 2
    if not items:
        score += 4
    return score


def greet(name: str) -> str:
    text = "hi " + name + "\t\"q\" \\ '\n"
    text += '!'
    return text


def build(count: int) -> str:
    out = ""
    for i in range(count):
        out += str(i)
    return out


def compare_text(a: str, b: str) -> str:
    result = ""
    if a < b:
        result += "lt "
    if a == b:
        result += "eq "
    if a >= b:
        result += "ge "
    if a in b:
        result += "in "
    if a not in b:
        result += "out "
    return result


def unicode_len(s: str) -> int:
    return len(s)


def char_at(s: str, i: int) -> str:
    return s[i]


def cut(s: str, a: int, b: int) -> str:
    return s[a:b] + "|" + s[a:] + "|" + s[:b] + "|" + s[:]


def reverse_text(s: str) -> str:
    out = ""
    for c in s:
        out = c + out
    return out


def search(s: str, t: str) -> int:
    total = s.find(t) * 1000 + s.rfind(t) * 100
    if s.startswith(t):
        total += 10
    if s.endswith(t):
        total += 1
    return total


def tidy(s: str, t: str) -> str:
    return s.replace("aa", t) + str(s.count("aa"))


def split_join(s: str) -> str:
    parts: list[str] = s.split(",")
    for piece in s.split("é"):
        parts.append(piece)
    return "/".join(parts)


def checksum(s: str) -> int:
    total = 0
    for c in s:
        total = (total * 31 + ord(c)) % 1000003
    return total


def label(n: int) -> str:
    return "n=" + str(n)


def squares(n: int) -> list[int]:
    result: list[int] = []
    for i in range(n):
        result.append(i * i)
    return result


def evens(n: int) -> list[int]:
    result = [0]
    for i in range(2, n, 2):
        result.append(i)
    return result


def evens_contains(n: int, x: int) -> bool:
    values: list[int] = evens(n)
    return x in values


def counters(s: str) -> list[int]:
    counts: list[int] = [0, 0, 0]
    for c in s:
        if c == "a":
            counts[0] += 1
        elif c == "b":
            counts[1] += 1
        else:
            counts[2] = counts[2] + 1
    return counts


def largest(values: list[int]) -> int:
    best = values[0]
    for i in range(1, len(values)):
        if values[i] > best:
            best = values[i]
    return best * 100 + values[-1]


def tail(values: list[str], a: int) -> list[str]:
    copy: list[str] = values[a:]
    copy = copy[:]
    return copy


def sum_all(values: list[int]) -> int:
    result = 0
    for v in values:
        result += v
    return result


def clamp_builtin(x: int, low: int, high: int) -> int:
    return max(low, min(x, high))


def grade(score: int) -> str:
    if score >= 90:
        letter = "A"
    elif score >= 50:
        letter = "B"
    else:
        if score < 0:
            raise ValueError("negative score")
        letter = "F"
    return letter


def gcd(a: int, b: int) -> int:
    while b != 0:
        t = b
        b = a % b
        a = t
    return abs(a)


def first_power(limit: int) -> int:
    value = 1
    seen = 0
    while True:
        value *= 2
        seen += 1
        if seen % 3 == 0:
            continue
        if value > limit:
            break
        else:
            pass
    return value


def countdown(n: int) -> list[int]:
    result: list[int] = []
    for i in range(n, -n, -2):
        result.append(i)
    for i in range(2):
        result.append(i)
    return result


def sign_word(n: int) -> str:
    return "neg" if n < 0 else "zero" if n == 0 else "pos"


def apply_all(s: str, n: int) -> int:
    values: list[int] = squares(n)
    extra = sum_all(values)
    return extra + checksum(s)


def product(a: int, b: int) -> int:
    return a * b


def shift_left(a: int) -> int:
    return a << 62


def magnitude(a: int) -> int:
    return abs(a)


def augment(a: int, b: int, s: str) -> str:
    a -= b
    a *= 3
    a //= b
    a %= 7
    s += "!"
    return s + str(a)


def adjust(n: int) -> list[int]:
    xs: list[int] = [n, n, n]
    xs[-1] = n + 1
    xs[0] -= 2
    xs[1] *= 5
    return xs


def greeting(name: str = "a\"b", times: int = -2, loud: bool = True) -> str:
    return name + str(times) if loud else name


def fib(n: int) -> int:
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


def forward(n: int) -> int:
    return later(n) + 1


def later(n: int) -> int:
    return n * 2


def reuse(n: int) -> int:
    count = 0
    for i in range(n):
        inner = i
        count += inner
    for i in range(n):
        inner = i * 2
        count += inner
    while n:
        n -= 1
        count += 1
    return count


def shrink(n: int, s: str) -> str:
    out = ""
    for i in range(n):
        n -= 1
        out += str(i) + ":" + str(n) + " "
    for c in s[1:]:
        out += c
    items: list[str] = [out]
    if items:
        return items[0]
    return ""


def early(flag: int) -> int:
    if flag > 0:
        value = 1
        return value
    value = 2
    return value
