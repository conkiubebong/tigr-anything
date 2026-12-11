"""Application boundary for the migration fixture."""

import json
from engine import run
from blocked_consumer import via_eval
from pkg import parser


def run_command(value: int) -> str:
    result = run(value)
    if value < 0:
        result = via_eval("1")
    return json.dumps({"value": result, "tag": parser.parse("fixture")})


if __name__ == "__main__":
    print(run_command(3))
