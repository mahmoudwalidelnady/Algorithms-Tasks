"""OS Priority Task Scheduler simulation powered by a custom Max-Heap.

Demonstrates dynamic task arrivals across CPU clock ticks, deterministic FIFO
tie-breaking for equal-priority tasks, starvation-prevention priority aging via
``MaxHeap.increase_key``, step-by-step console logging, a final execution
summary table, and an interactive CLI mode (``--interactive``).
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
import shlex
import sys

from max_heap import MaxHeap, Task


@dataclass(frozen=True)
class ScheduledJob:
    """Represents a task scheduled to arrive at a specific CPU clock tick."""

    arrival_tick: int
    task_id: str
    task_name: str
    priority: int


@dataclass(frozen=True)
class ExecutionRecord:
    """Captures execution metrics for a dispatched task."""

    order: int
    exec_tick: int
    arrival_tick: int
    task_id: str
    task_name: str
    initial_priority: int
    effective_priority: int
    wait_ticks: int
    boosted: bool


class OSScheduler:
    """Discrete-tick OS CPU scheduler backed by a pure-Python ``MaxHeap``."""

    def __init__(
        self,
        aging_threshold: int | None = 6,
        aging_boost: int = 60,
    ) -> None:
        """Initialize the scheduler.

        Args:
            aging_threshold: Number of ticks a waiting task may sit in the ready
                queue before receiving an automatic starvation-prevention boost.
                Set to ``None`` to disable aging.
            aging_boost: Priority increment applied when aging triggers.
        """
        self.heap = MaxHeap()
        self.aging_threshold = aging_threshold
        self.aging_boost = aging_boost
        self._arrivals_by_tick: dict[int, list[ScheduledJob]] = defaultdict(list)
        self._metadata: dict[str, ScheduledJob] = {}
        self._arrival_seq = 0
        self._boosted_ids: set[str] = set()

    def add_job(
        self,
        arrival_tick: int,
        task_id: str,
        task_name: str,
        priority: int,
    ) -> None:
        """Register a task to arrive at ``arrival_tick``."""
        if arrival_tick < 0:
            raise ValueError("arrival_tick must be non-negative.")
        if task_id in self._metadata:
            raise ValueError(f"Duplicate task_id '{task_id}' in scheduler scenario.")
        job = ScheduledJob(
            arrival_tick=arrival_tick,
            task_id=task_id,
            task_name=task_name,
            priority=priority,
        )
        self._arrivals_by_tick[arrival_tick].append(job)
        self._metadata[task_id] = job

    def _format_heap_state(self) -> str:
        """Format the ready queue in priority order without mutating the heap."""
        if self.heap.is_empty():
            return "[]"
        ordered = self.heap.sorted_preview()
        items = [f"{t.task_id}(p={t.priority}, seq={t.arrival_order})" for t in ordered]
        return "[" + ", ".join(items) + "]"

    def _apply_aging(self, current_tick: int, verbose: bool) -> None:
        """Boost tasks that have waited at least ``aging_threshold`` ticks."""
        if self.aging_threshold is None or self.heap.is_empty():
            return

        candidates = [
            task
            for task in self.heap.to_list()
            if task.task_id not in self._boosted_ids
            and (current_tick - self._metadata[task.task_id].arrival_tick)
            >= self.aging_threshold
        ]
        for task in candidates:
            new_prio = task.priority + self.aging_boost
            self.heap.increase_key(task.task_id, new_prio)
            self._boosted_ids.add(task.task_id)
            if verbose:
                waited = current_tick - self._metadata[task.task_id].arrival_tick
                print(
                    f"  [BOOST]   {task.task_id} ({task.task_name}) waited {waited} ticks "
                    f"-> priority {task.priority} -> {new_prio}"
                )

    def run(self, verbose: bool = True) -> list[ExecutionRecord]:
        """Execute all scheduled jobs tick-by-tick until all queues drain."""
        if not self._arrivals_by_tick:
            if verbose:
                print("No tasks scheduled.")
            return []

        max_arrival_tick = max(self._arrivals_by_tick.keys())
        tick = 0
        execution_order = 0
        records: list[ExecutionRecord] = []
        idle_ticks = 0

        if verbose:
            print("=" * 78)
            print("OS PRIORITY TASK SCHEDULER SIMULATION (Max-Heap Ready Queue)")
            print("=" * 78)
            if self.aging_threshold is not None:
                print(
                    f"Starvation Aging: ENABLED (threshold={self.aging_threshold} ticks, "
                    f"boost=+{self.aging_boost})"
                )
            else:
                print("Starvation Aging: DISABLED")
            print("-" * 78)

        while tick <= max_arrival_tick or not self.heap.is_empty():
            if verbose:
                print(f"\n[TICK {tick:02d}]")

            # 1. Enqueue tasks arriving at this clock tick
            arrivals = self._arrivals_by_tick.get(tick, [])
            for job in arrivals:
                task = Task(
                    priority=job.priority,
                    arrival_order=self._arrival_seq,
                    task_id=job.task_id,
                    task_name=job.task_name,
                )
                self._arrival_seq += 1
                self.heap.insert(task)
                if verbose:
                    print(
                        f"  [ARRIVE]  {job.task_id} | prio={job.priority:>3} | "
                        f"seq={task.arrival_order:>2} | {job.task_name}"
                    )

            # 2. Apply starvation-prevention aging if any waiting task qualifies
            self._apply_aging(tick, verbose=verbose)

            # 3. Inspect ready queue before dispatching
            if verbose:
                print(
                    f"  [QUEUE]   size={len(self.heap)} | ready={self._format_heap_state()}"
                )

            # 4. Extract highest-priority task for CPU execution (or idle)
            if self.heap.is_empty():
                idle_ticks += 1
                if verbose:
                    print("  [CPU]     IDLE (ready queue empty)")
            else:
                dispatched = self.heap.extract_max()
                execution_order += 1
                meta = self._metadata[dispatched.task_id]
                wait_ticks = tick - meta.arrival_tick
                record = ExecutionRecord(
                    order=execution_order,
                    exec_tick=tick,
                    arrival_tick=meta.arrival_tick,
                    task_id=dispatched.task_id,
                    task_name=dispatched.task_name,
                    initial_priority=meta.priority,
                    effective_priority=dispatched.priority,
                    wait_ticks=wait_ticks,
                    boosted=dispatched.task_id in self._boosted_ids,
                )
                records.append(record)
                if verbose:
                    boost_tag = " [AGED]" if record.boosted else ""
                    print(
                        f"  [DISPATCH] #{record.order:02d} -> {dispatched.task_id} "
                        f"({dispatched.task_name}) | prio={dispatched.priority}{boost_tag} "
                        f"| waited={wait_ticks} ticks | remaining={len(self.heap)}"
                    )

            tick += 1

        if verbose:
            self.print_summary(records, total_ticks=tick, idle_ticks=idle_ticks)

        return records

    @staticmethod
    def print_summary(
        records: list[ExecutionRecord],
        total_ticks: int,
        idle_ticks: int,
    ) -> None:
        """Print a formatted final execution order and metrics table."""
        print("\n" + "=" * 78)
        print("FINAL CPU EXECUTION ORDER & SUMMARY")
        print("=" * 78)
        header = (
            f"{'#':>2}  {'Tick':>4}  {'ID':<7}  {'Task Name':<28}  "
            f"{'Arr':>3}  {'InitP':>5}  {'EffP':>5}  {'Wait':>4}  {'Note'}"
        )
        print(header)
        print("-" * len(header))

        for rec in records:
            note = "Aged (+boost)" if rec.boosted else "-"
            print(
                f"{rec.order:>2}  {rec.exec_tick:>4}  {rec.task_id:<7}  "
                f"{rec.task_name:<28}  {rec.arrival_tick:>3}  "
                f"{rec.initial_priority:>5}  {rec.effective_priority:>5}  "
                f"{rec.wait_ticks:>4}  {note}"
            )

        avg_wait = (
            sum(r.wait_ticks for r in records) / len(records) if records else 0.0
        )
        boosted_count = sum(1 for r in records if r.boosted)
        print("-" * len(header))
        print(
            f"Total Tasks Executed: {len(records)} | Total Ticks: {total_ticks} | "
            f"CPU Idle Ticks: {idle_ticks} | Boosted Tasks: {boosted_count} | "
            f"Avg Wait: {avg_wait:.2f} ticks"
        )
        print("=" * 78)


def build_default_scenario(enable_aging: bool = True) -> OSScheduler:
    """Construct a realistic multi-subsystem OS workload scenario."""
    scheduler = OSScheduler(
        aging_threshold=6 if enable_aging else None,
        aging_boost=60,
    )

    workload = [
        # Tick 0: mixed boot/background + UI + network arrival
        (0, "BG-01", "Background Disk Indexing", 20),
        (0, "NET-01", "Network Packet RX #1", 60),
        (0, "UI-01", "UI Frame Compositor", 80),
        # Tick 1: hardware timer interrupt + equal-priority network packet (FIFO test)
        (1, "IRQ-01", "Kernel Timer Interrupt", 98),
        (1, "NET-02", "Network Packet RX #2", 60),
        # Tick 2: real-time audio + low-priority garbage collection
        (2, "GC-01", "Garbage Collection Sweep", 15),
        (2, "AUD-01", "Real-Time Audio Buffer", 85),
        # Tick 3: UI input event
        (3, "UI-02", "UI Input Event Handler", 80),
        # Tick 4: NVMe interrupt
        (4, "IRQ-02", "NVMe I/O Completion IRQ", 95),
        # Tick 5: elevated network TLS handshake
        (5, "NET-03", "TLS Handshake Packet", 65),
        # Tick 7: window redraw (arrives right as BG-01 ages past threshold)
        (7, "UI-03", "Window Redraw Pass", 75),
        # Tick 12: post-idle burst with high-priority thermal IRQ + logging
        (12, "IRQ-03", "Thermal Sensor Interrupt", 99),
        (12, "LOG-01", "Kernel Ring-Buffer Flush", 30),
    ]

    for tick, task_id, name, prio in workload:
        scheduler.add_job(tick, task_id, name, prio)

    return scheduler


def _print_interactive_help() -> None:
    print(
        "\nAvailable commands:\n"
        "  insert <priority> <task_id> <task_name>  Insert a new task (or type 'insert' for prompts)\n"
        "  extract-max                              Remove & execute highest-priority task\n"
        "  peek                                     Inspect highest-priority task without removing\n"
        "  increase-key <task_id> <new_priority>    Boost a waiting task's priority\n"
        "  view                                     Display current heap array & priority order\n"
        "  help                                     Show this help message\n"
        "  quit / exit                              Exit interactive mode\n"
    )


def run_interactive_cli() -> None:
    """Run an interactive REPL for manipulating the MaxHeap directly."""
    heap = MaxHeap()
    arrival_seq = 0

    print("=" * 68)
    print("INTERACTIVE MAX-HEAP TASK SCHEDULER CLI")
    print("=" * 68)
    _print_interactive_help()

    while True:
        try:
            raw = input("scheduler> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting interactive scheduler.")
            break

        if not raw:
            continue

        try:
            parts = shlex.split(raw)
        except ValueError as exc:
            print(f"Parse error: {exc}")
            continue

        cmd = parts[0].lower()

        if cmd in ("quit", "exit", "q"):
            print("Goodbye.")
            break
        if cmd == "help":
            _print_interactive_help()
            continue

        if cmd == "insert":
            try:
                if len(parts) == 1:
                    prio = int(input("  Priority (int): ").strip())
                    task_id = input("  Task ID: ").strip()
                    task_name = input("  Task Name: ").strip()
                elif len(parts) >= 4:
                    prio = int(parts[1])
                    task_id = parts[2]
                    task_name = " ".join(parts[3:])
                else:
                    print("Usage: insert <priority> <task_id> <task_name>")
                    continue

                if not task_id or not task_name:
                    print("Error: task_id and task_name must be non-empty.")
                    continue

                task = Task(
                    priority=prio,
                    arrival_order=arrival_seq,
                    task_id=task_id,
                    task_name=task_name,
                )
                heap.insert(task)
                arrival_seq += 1
                print(
                    f"Inserted: {task.task_id} ('{task.task_name}', "
                    f"prio={task.priority}, seq={task.arrival_order}) | heap size={len(heap)}"
                )
            except ValueError as exc:
                print(f"Error: {exc}")
            continue

        if cmd in ("extract-max", "extract_max", "extract"):
            try:
                task = heap.extract_max()
                print(
                    f"Extracted: {task.task_id} ('{task.task_name}', "
                    f"prio={task.priority}, seq={task.arrival_order}) | remaining={len(heap)}"
                )
            except IndexError as exc:
                print(f"Heap empty: {exc}")
            continue

        if cmd in ("peek", "peek-max", "peek_max"):
            try:
                task = heap.peek_max()
                print(
                    f"Top task: {task.task_id} ('{task.task_name}', "
                    f"prio={task.priority}, seq={task.arrival_order})"
                )
            except IndexError as exc:
                print(f"Heap empty: {exc}")
            continue

        if cmd in ("increase-key", "increase_key", "boost"):
            if len(parts) != 3:
                print("Usage: increase-key <task_id> <new_priority>")
                continue
            task_id = parts[1]
            try:
                new_prio = int(parts[2])
                updated = heap.increase_key(task_id, new_prio)
                print(
                    f"Boosted: {updated.task_id} ('{updated.task_name}') -> prio={updated.priority}"
                )
            except (KeyError, ValueError) as exc:
                print(f"Error: {exc}")
            continue

        if cmd == "view":
            if heap.is_empty():
                print("Heap is empty (size=0).")
            else:
                print(f"Heap size: {len(heap)}")
                print("Heap array (level-order):")
                for idx, t in enumerate(heap.to_list()):
                    print(
                        f"  [{idx}] {t.task_id:<8} prio={t.priority:<4} "
                        f"seq={t.arrival_order:<3} name='{t.task_name}'"
                    )
                print("Dispatch preview (priority order):")
                for rank, t in enumerate(heap.sorted_preview(), start=1):
                    print(
                        f"  #{rank:<2} {t.task_id:<8} prio={t.priority:<4} "
                        f"seq={t.arrival_order:<3} name='{t.task_name}'"
                    )
            continue

        print(f"Unknown command '{cmd}'. Type 'help' for available commands.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="OS Priority Task Scheduler using a custom Max-Heap."
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Launch interactive CLI mode (insert, extract-max, peek, view).",
    )
    parser.add_argument(
        "--no-aging",
        action="store_true",
        help="Disable automatic starvation-prevention priority aging in simulation.",
    )
    args = parser.parse_args(argv)

    if args.interactive:
        run_interactive_cli()
    else:
        scheduler = build_default_scenario(enable_aging=not args.no_aging)
        scheduler.run(verbose=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
