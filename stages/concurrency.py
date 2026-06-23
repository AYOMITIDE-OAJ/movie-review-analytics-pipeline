"""Run independent, I/O-bound stage calls concurrently."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

MAX_WORKERS = 16


def gather(tasks: list[Callable[[], Any]], max_workers: int = MAX_WORKERS) -> list[Any]:
    """Run zero-arg callables concurrently and return results in input order."""
    if len(tasks) <= 1:
        return [task() for task in tasks]
    with ThreadPoolExecutor(max_workers=min(max_workers, len(tasks))) as pool:
        return list(pool.map(lambda task: task(), tasks))
