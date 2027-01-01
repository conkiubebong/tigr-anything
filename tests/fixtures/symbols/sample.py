"""Module doc.
def ghost_doc():
"""
import os
from typing import (
    Protocol,
)

# def ghost_comment():
TEXT = f"{ {'a': 1}["a"] } def ghost_f(): {{"


class Color(Enum):
    RED = 1


class Reader(Protocol):
    def read(self, size: int = -1) -> bytes: ...


@dataclass
class Box(Generic[T]):
    @property
    def value(self) -> T:
        return self._value

    @value.setter
    def value(self, item: T) -> None:
        self._value = item

    async def _load(
        self,
        key: str = ")",
    ) -> dict[str, int]:
        def inner():
            return """
def ghost_triple():
"""
        return {}

    def __len__(self): return 0


if True:
    def choose[T](x: T) -> T:
        return x
