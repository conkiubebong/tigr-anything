"""Originals for the Python unit workflow."""


def word_counts(text: str, minimum: int = 1) -> dict[str, int]:
    if minimum < 1:
        raise ValueError("minimum must be positive")
    counts: dict[str, int] = {}
    for word in text.split(" "):
        if word:
            counts[word] = counts.get(word, 0) + 1
    return {word: count for word, count in counts.items() if count >= minimum}


def normalize(values: list[float], scale: float) -> float:
    total = 0.0
    for index in range(len(values)):
        values[index] = values[index] * scale
        total += values[index]
    print("scaled", len(values))
    return total / len(values)


def group(rows: list[list[str]]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for row in rows:
        if len(row) < 2:
            raise IndexError("short row")
        result.setdefault(row[0], []).append(row[1])
    return result
