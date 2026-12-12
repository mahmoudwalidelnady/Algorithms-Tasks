"""Pure-Python Max-Heap implementation for priority-based OS task scheduling.

This module implements a binary Max-Heap from scratch without using ``heapq``.
Each stored task carries ``(priority, arrival_order, task_id, task_name)`` so
that ties in priority are broken deterministically in FIFO order (earliest
``arrival_order`` first).
"""

from __future__ import annotations

from typing import Iterable, NamedTuple, Union


class Task(NamedTuple):
    """Represents a schedulable task stored in the Max-Heap.

    Attributes:
        priority: Scheduling priority (higher value = higher priority).
        arrival_order: Monotonic sequence number used for deterministic FIFO
            tie-breaking when two tasks have identical priority.
        task_id: Unique identifier for the task.
        task_name: Human-readable task description.
    """

    priority: int
    arrival_order: int
    task_id: str
    task_name: str


TaskInput = Union[Task, tuple[int, int, str, str]]


class MaxHeap:
    """Array-backed binary Max-Heap supporting deterministic FIFO tie-breaking
    and O(log n) dynamic priority boosts via ``increase_key``.
    """

    def __init__(self, tasks: Iterable[TaskInput] | None = None) -> None:
        """Initialize an empty MaxHeap or populate it from an iterable of tasks."""
        self._heap: list[Task] = []
        self._positions: dict[str, int] = {}
        if tasks is not None:
            for task in tasks:
                self.insert(task)

    def __len__(self) -> int:
        """Return the number of tasks currently in the heap."""
        return len(self._heap)

    def is_empty(self) -> bool:
        """Return True if the heap contains no tasks."""
        return len(self._heap) == 0

    @staticmethod
    def _parent(index: int) -> int:
        """Return the parent index for a node at ``index``."""
        return (index - 1) // 2

    @staticmethod
    def _left(index: int) -> int:
        """Return the left child index for a node at ``index``."""
        return 2 * index + 1

    @staticmethod
    def _right(index: int) -> int:
        """Return the right child index for a node at ``index``."""
        return 2 * index + 2

    @staticmethod
    def _normalize_task(task: TaskInput) -> Task:
        """Validate and convert a 4-tuple or Task into a ``Task`` instance."""
        if isinstance(task, Task):
            return task
        if not isinstance(task, tuple) or len(task) != 4:
            raise TypeError(
                "Task must be a Task or 4-tuple (priority, arrival_order, task_id, task_name)."
            )
        priority, arrival_order, task_id, task_name = task
        return Task(priority, arrival_order, task_id, task_name)

    def _has_higher_priority(self, i: int, j: int) -> bool:
        """Return True if task at index ``i`` strictly outranks task at index ``j``.

        Higher numeric ``priority`` wins; ties are broken by smaller
        ``arrival_order`` (FIFO).
        """
        task_a = self._heap[i]
        task_b = self._heap[j]
        if task_a.priority != task_b.priority:
            return task_a.priority > task_b.priority
        return task_a.arrival_order < task_b.arrival_order

    def _swap(self, i: int, j: int) -> None:
        """Swap two nodes in the heap and update the ID-to-index map."""
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]
        self._positions[self._heap[i].task_id] = i
        self._positions[self._heap[j].task_id] = j

    def _sift_up(self, index: int) -> None:
        """Restore the max-heap invariant by moving the node at ``index`` upward."""
        while index > 0:
            parent_idx = self._parent(index)
            if self._has_higher_priority(index, parent_idx):
                self._swap(index, parent_idx)
                index = parent_idx
            else:
                break

    def _sift_down(self, index: int) -> None:
        """Restore the max-heap invariant by moving the node at ``index`` downward."""
        size = len(self._heap)
        while True:
            best = index
            left = self._left(index)
            right = self._right(index)

            if left < size and self._has_higher_priority(left, best):
                best = left
            if right < size and self._has_higher_priority(right, best):
                best = right

            if best == index:
                break
            self._swap(index, best)
            index = best

    def insert(self, task: TaskInput) -> None:
        """Insert a task into the heap and restore the max-heap property in O(log n)."""
        normalized = self._normalize_task(task)
        if normalized.task_id in self._positions:
            raise ValueError(
                f"Duplicate task_id '{normalized.task_id}' already present in heap."
            )
        idx = len(self._heap)
        self._heap.append(normalized)
        self._positions[normalized.task_id] = idx
        self._sift_up(idx)

    def peek_max(self) -> Task:
        """Return the highest-priority task without removing it in O(1) time."""
        if self.is_empty():
            raise IndexError("Cannot peek_max() on an empty MaxHeap.")
        return self._heap[0]

    def extract_max(self) -> Task:
        """Remove and return the highest-priority task in O(log n) time."""
        if self.is_empty():
            raise IndexError("Cannot extract_max() from an empty MaxHeap.")

        top_task = self._heap[0]
        last_task = self._heap.pop()
        del self._positions[top_task.task_id]

        if self._heap:
            self._heap[0] = last_task
            self._positions[last_task.task_id] = 0
            self._sift_down(0)

        return top_task

    def increase_key(self, task_id: str, new_priority: int) -> Task:
        """Boost a waiting task's priority and sift up in O(log n) time.

        Args:
            task_id: Identifier of the waiting task inside the heap.
            new_priority: New priority value (must be >= current priority).

        Returns:
            The updated ``Task`` object.
        """
        if task_id not in self._positions:
            raise KeyError(f"Task '{task_id}' not found in heap.")

        idx = self._positions[task_id]
        current = self._heap[idx]
        if new_priority < current.priority:
            raise ValueError(
                f"New priority ({new_priority}) cannot be lower than current priority ({current.priority})."
            )
        if new_priority == current.priority:
            return current

        updated = Task(
            priority=new_priority,
            arrival_order=current.arrival_order,
            task_id=current.task_id,
            task_name=current.task_name,
        )
        self._heap[idx] = updated
        self._sift_up(idx)
        return updated

    def contains(self, task_id: str) -> bool:
        """Return True if a task with ``task_id`` is currently waiting in the heap."""
        return task_id in self._positions

    def to_list(self) -> list[Task]:
        """Return a shallow copy of the internal heap array (level-order)."""
        return list(self._heap)

    def sorted_preview(self) -> list[Task]:
        """Return tasks sorted by scheduling order without mutating the heap."""
        return sorted(self._heap, key=lambda t: (-t.priority, t.arrival_order))

    def __repr__(self) -> str:
        return f"MaxHeap(size={len(self._heap)}, tasks={self._heap!r})"
