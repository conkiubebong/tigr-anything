from importlib import import_module


def evaluate(expression: str) -> int:
    return eval(expression)


def module_name(name: str) -> str:
    return import_module(name).__name__
