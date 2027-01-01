TOTAL = 0


def leaf(value: int) -> int:
    global TOTAL
    TOTAL += value
    return value


class Box:
    def __init__(self, item: int) -> None:
        self.item = item

    def unpack(self) -> int:
        if self.item < 0:
            raise ValueError("negative")
        return leaf(self.item)


class Other:
    def twin(self) -> None:
        pass


class Third:
    def twin(self) -> None:
        pass