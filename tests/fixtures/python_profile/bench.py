"""Owned runnable workload shared with the upstream profiler."""

import sys
import time
from payload import cold_loop, hot_loop, recursive


def workload(limit: int) -> int:
    return hot_loop(limit) + hot_loop(limit) + cold_loop(32) + recursive(6)


if __name__ == "__main__":
    if sys.argv[1] == "--fail":
        raise SystemExit(7)
    if sys.argv[1] == "--hang":
        time.sleep(10)
    print(workload(int(sys.argv[1])))
