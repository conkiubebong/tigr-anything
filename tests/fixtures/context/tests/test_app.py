from pkg import app


def test_run() -> None:
    assert app.run(11) == 10
