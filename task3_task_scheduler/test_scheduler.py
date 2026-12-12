"""Comprehensive unit tests for MaxHeap and OSScheduler."""

from __future__ import annotations

import io
import os
import random
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

# Ensure local imports work regardless of current working directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from max_heap import MaxHeap, Task
from scheduler_sim import OSScheduler, build_default_scenario, run_interactive_cli


class TestMaxHeap(unittest.TestCase):
    """Unit tests for the pure-Python MaxHeap data structure."""

    def _assert_heap_invariant(self, heap: MaxHeap) -> None:
        """Verify max-heap property (including FIFO tie-breaking) and index map."""
        items = heap.to_list()
        n = len(items)
        for i in range(n):
            self.assertEqual(heap._positions[items[i].task_id], i)
            for child in (2 * i + 1, 2 * i + 2):
                if child < n:
                    parent_key = (items[i].priority, -items[i].arrival_order)
                    child_key = (items[child].priority, -items[child].arrival_order)
                    self.assertGreaterEqual(
                        parent_key,
                        child_key,
                        f"Heap invariant violated at parent={i}, child={child}: "
                        f"{items[i]} vs {items[child]}",
                    )
        self.assertEqual(len(heap._positions), n)

    def test_empty_heap_edge_cases(self) -> None:
        heap = MaxHeap()
        self.assertTrue(heap.is_empty())
        self.assertEqual(len(heap), 0)
        with self.assertRaises(IndexError):
            heap.peek_max()
        with self.assertRaises(IndexError):
            heap.extract_max()

    def test_insert_accepts_tuples_and_task_objects(self) -> None:
        heap = MaxHeap()
        heap.insert((10, 0, "T1", "Tuple Task"))
        heap.insert(Task(25, 1, "T2", "NamedTuple Task"))

        self.assertFalse(heap.is_empty())
        self.assertEqual(len(heap), 2)
        self._assert_heap_invariant(heap)

        top = heap.peek_max()
        self.assertEqual(top, Task(25, 1, "T2", "NamedTuple Task"))
        self.assertEqual(len(heap), 2)  # peek_max does not remove

        self.assertEqual(heap.extract_max().task_id, "T2")
        self.assertEqual(heap.extract_max().task_id, "T1")
        self.assertTrue(heap.is_empty())

    def test_extract_max_ordering(self) -> None:
        priorities = [12, 99, 3, 45, 78, 1, 64, -5, 50, 100, 33]
        heap = MaxHeap()
        for seq, prio in enumerate(priorities):
            heap.insert((prio, seq, f"T{seq}", f"Task {seq}"))
            self._assert_heap_invariant(heap)

        extracted_priorities = []
        while not heap.is_empty():
            extracted_priorities.append(heap.extract_max().priority)
            self._assert_heap_invariant(heap)

        self.assertEqual(extracted_priorities, sorted(priorities, reverse=True))

    def test_duplicate_priorities_fifo_tie_breaking(self) -> None:
        heap = MaxHeap()
        # Insert interleaved priorities and equal-priority groups
        tasks = [
            (50, 0, "A0", "Group50-First"),
            (80, 1, "H1", "High-First"),
            (50, 2, "A1", "Group50-Second"),
            (20, 3, "L1", "Low-First"),
            (50, 4, "A2", "Group50-Third"),
            (80, 5, "H2", "High-Second"),
            (50, 6, "A3", "Group50-Fourth"),
        ]
        for t in tasks:
            heap.insert(t)
            self._assert_heap_invariant(heap)

        order = []
        while not heap.is_empty():
            order.append(heap.extract_max().task_id)
            self._assert_heap_invariant(heap)

        self.assertEqual(order, ["H1", "H2", "A0", "A1", "A2", "A3", "L1"])

    def test_increase_key_promotes_to_root_and_preserves_fifo(self) -> None:
        heap = MaxHeap(
            [
                (90, 0, "T0", "Kernel IRQ"),
                (70, 1, "T1", "UI Render"),
                (50, 2, "T2", "Net Packet"),
                (10, 3, "T3", "Garbage Collector"),
                (20, 4, "T4", "Indexer"),
            ]
        )
        self._assert_heap_invariant(heap)

        # Boost lowest task T3 above current root
        updated = heap.increase_key("T3", 95)
        self.assertEqual(updated.priority, 95)
        self.assertEqual(updated.arrival_order, 3)
        self.assertEqual(heap.peek_max().task_id, "T3")
        self._assert_heap_invariant(heap)

        # Boost T4 to tie T1 at 70; T1 arrived earlier (seq=1 < seq=4)
        heap.increase_key("T4", 70)
        self._assert_heap_invariant(heap)

        # No-op equal priority increase
        same = heap.increase_key("T2", 50)
        self.assertEqual(same.priority, 50)

        extracted = [heap.extract_max().task_id for _ in range(len(heap))]
        self.assertEqual(extracted, ["T3", "T0", "T1", "T4", "T2"])

    def test_increase_key_errors_and_validation(self) -> None:
        heap = MaxHeap([(40, 0, "T1", "Task 1")])

        with self.assertRaises(KeyError):
            heap.increase_key("MISSING", 100)

        with self.assertRaises(ValueError):
            heap.increase_key("T1", 30)

        # Duplicate active task_id rejected, but reusable after extraction
        with self.assertRaises(ValueError):
            heap.insert((60, 1, "T1", "Duplicate"))

        heap.extract_max()
        with self.assertRaises(KeyError):
            heap.increase_key("T1", 90)

        heap.insert((60, 2, "T1", "Reused ID"))
        self.assertEqual(heap.peek_max().task_id, "T1")

        with self.assertRaises(TypeError):
            heap.insert("invalid-task")  # type: ignore[arg-type]

    def test_randomized_operations_match_reference_oracle(self) -> None:
        rng = random.Random(42)
        heap = MaxHeap()
        oracle: dict[str, Task] = {}
        seq = 0

        for step in range(250):
            op = rng.choices(["insert", "boost", "extract"], weights=[5, 2, 3])[0]

            if op == "insert" or not oracle:
                prio = rng.randint(1, 30)
                tid = f"J{step}"
                task = Task(prio, seq, tid, f"Job {seq}")
                seq += 1
                heap.insert(task)
                oracle[tid] = task
            elif op == "boost":
                tid = rng.choice(list(oracle.keys()))
                old = oracle[tid]
                new_prio = old.priority + rng.randint(0, 25)
                updated = heap.increase_key(tid, new_prio)
                oracle[tid] = updated
            else:
                expected = max(
                    oracle.values(),
                    key=lambda t: (t.priority, -t.arrival_order),
                )
                self.assertEqual(heap.peek_max(), expected)
                actual = heap.extract_max()
                self.assertEqual(actual, expected)
                del oracle[expected.task_id]

            self._assert_heap_invariant(heap)
            self.assertEqual(len(heap), len(oracle))

        while not heap.is_empty():
            expected = max(
                oracle.values(),
                key=lambda t: (t.priority, -t.arrival_order),
            )
            actual = heap.extract_max()
            self.assertEqual(actual, expected)
            del oracle[expected.task_id]
            self._assert_heap_invariant(heap)


class TestOSScheduler(unittest.TestCase):
    """Integration tests for OSScheduler simulation and interactive CLI."""

    def test_default_scenario_executes_all_tasks_and_boosts_starved_task(self) -> None:
        scheduler = build_default_scenario(enable_aging=True)
        records = scheduler.run(verbose=False)

        self.assertEqual(len(records), 13)
        executed_ids = [r.task_id for r in records]
        self.assertEqual(len(set(executed_ids)), 13)

        # Equal-priority NET-01 (tick 0) must run before NET-02 (tick 1)
        self.assertLess(
            executed_ids.index("NET-01"),
            executed_ids.index("NET-02"),
        )

        # Low-priority BG-01 (tick 0) should be aged via increase_key before tick 10
        bg_record = next(r for r in records if r.task_id == "BG-01")
        self.assertTrue(bg_record.boosted)
        self.assertGreater(bg_record.effective_priority, bg_record.initial_priority)

    def test_empty_scheduler(self) -> None:
        scheduler = OSScheduler()
        self.assertEqual(scheduler.run(verbose=False), [])

    def test_interactive_cli_commands(self) -> None:
        commands = [
            "insert 50 T1 Network Packet",
            "insert 90 T2 Kernel Interrupt",
            "peek",
            "increase-key T1 95",
            "view",
            "extract-max",
            "extract-max",
            "extract-max",
            "quit",
        ]
        buf = io.StringIO()
        with patch("builtins.input", side_effect=commands), redirect_stdout(buf):
            run_interactive_cli()

        output = buf.getvalue()
        self.assertIn("Top task: T2", output)
        self.assertIn("Boosted: T1 ('Network Packet') -> prio=95", output)
        self.assertIn("Extracted: T1", output)
        self.assertIn("Extracted: T2", output)
        self.assertIn("Heap empty:", output)


if __name__ == "__main__":
    unittest.main()
