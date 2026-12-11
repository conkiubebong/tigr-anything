from core import bucket, clamp, sum_range


def test_core() -> None:
    assert sum_range(4) == 6
    assert clamp(-2, 0, 5) == 0
    assert bucket(10, 4) == 2
