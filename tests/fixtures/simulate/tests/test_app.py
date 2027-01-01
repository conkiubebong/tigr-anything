from pkg import app


def test_run() -> None:
    assert app.run(5) == 6
