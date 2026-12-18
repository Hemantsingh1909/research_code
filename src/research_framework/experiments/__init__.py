"""Experimental evaluation package for the research framework."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .task_dataset import BenchmarkTask, load_dataset, load_task

__all__ = ["BenchmarkTask", "load_dataset", "load_task"]


def __getattr__(name: str) -> Any:
    if name in __all__:
        from . import task_dataset

        return getattr(task_dataset, name)
    raise AttributeError(name)
