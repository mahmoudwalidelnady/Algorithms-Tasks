# Task 3: OS Task Scheduler with Max-Heap

A pure-Python implementation of a **Binary Max-Heap** priority queue (without `heapq`) paired with a discrete-tick **Operating System CPU Task Scheduler** simulation, an interactive CLI mode, and a `unittest` verification suite.

## Project Structure

- [`max_heap.py`](max_heap.py) — From-scratch `MaxHeap` class and `Task` structure `(priority, arrival_order, task_id, task_name)` with deterministic FIFO tie-breaking and $O(\log n)$ `increase_key`.
- [`scheduler_sim.py`](scheduler_sim.py) — `OSScheduler` discrete-tick CPU simulation with dynamic task arrivals, starvation-prevention priority aging, step-by-step execution logs, summary metrics table, and `--interactive` CLI mode.
- [`test_scheduler.py`](test_scheduler.py) — Unit and integration tests using Python's built-in `unittest`.
- [`README.md`](README.md) — Architecture, complexity analysis, and usage guide.

---

## How the Max-Heap Works

The `MaxHeap` represents a complete binary tree inside a dynamic Python list (`self._heap`), where parent/child relationships are computed in $O(1)$ via index arithmetic:

- `_parent(i) = (i - 1) // 2`
- `_left(i)   = 2 * i + 1`
- `_right(i)  = 2 * i + 2`

### Max-Heap Invariant & Deterministic FIFO Tie-Breaking

Every node stores a `Task(priority, arrival_order, task_id, task_name)` record. For any non-root node at index $i$ with parent $p$:

1. `heap[p].priority > heap[i].priority`, **or**
2. `heap[p].priority == heap[i].priority` **and** `heap[p].arrival_order < heap[i].arrival_order`.

Because earlier arrivals receive strictly smaller `arrival_order` values, equal-priority tasks are guaranteed to dispatch in **deterministic FIFO order** regardless of internal heap swaps.

### Core Operations

- **`INSERT` (`insert(task)`)**: Appends the new task at the end of `self._heap` (next available leaf in level-order), records its index in `self._positions`, and calls `_sift_up(index)` to swap upward while it outranks its parent.
- **`EXTRACT-MAX` (`extract_max()`)**: Saves the root (`self._heap[0]`), pops the last leaf and moves it to index `0`, removes the extracted ID from `self._positions`, and calls `_sift_down(0)` to swap downward with the highest-priority child until the heap property is restored.
- **`PEEK-MAX` (`peek_max()`)**: Reads `self._heap[0]` directly without modifying the heap.
- **`INCREASE-KEY` (`increase_key(task_id, new_priority)`)**: Looks up the waiting task's array index in $O(1)$ via `self._positions[task_id]`, updates its priority (preserving its original `arrival_order`), and calls `_sift_up(index)`.

---

## Time & Space Complexity

Let $n$ be the number of tasks currently stored in the heap. Because a complete binary tree of $n$ nodes has height $\lfloor \log_2 n \rfloor$:

| Operation | Time Complexity | Space Complexity (Auxiliary) | Notes |
|---|---|---|---|
| `insert(task)` | $O(\log n)$ | $O(1)$ | Appends at leaf; `_sift_up` traverses at most $\lfloor \log_2 n \rfloor$ levels. |
| `extract_max()` | $O(\log n)$ | $O(1)$ | Swaps root with last leaf; `_sift_down` traverses at most $\lfloor \log_2 n \rfloor$ levels. |
| `peek_max()` | $O(1)$ | $O(1)$ | Direct array access at index `0`. |
| `increase_key(task_id, new_priority)` | $O(\log n)$ | $O(1)$ | $O(1)$ index lookup via `_positions` + `_sift_up` along root path. |
| `is_empty()` / `__len__()` | $O(1)$ | $O(1)$ | Constant-time length check. |
| **Total Heap Storage** | — | $O(n)$ | Stores $n$ tasks in `_heap` and $n$ index entries in `_positions`. |

---

## How the OS Scheduler Simulation Operates

`OSScheduler` models a single-core CPU executing one highest-priority task per clock tick across a multi-subsystem workload (Kernel Interrupts, Real-Time Audio, UI Rendering, Network Packets, Background Disk Indexing, Garbage Collection, and Kernel Logging):

1. **Dynamic Arrivals (`[ARRIVE]`)**: At each clock tick, tasks scheduled for that tick are assigned a monotonic `arrival_order` and inserted into the `MaxHeap` ready queue.
2. **Starvation Prevention / Aging (`[BOOST]`)**: Any waiting task whose wait time reaches `aging_threshold` (default: `6` ticks) receives a priority boost via `heap.increase_key(...)` so low-priority background work is never indefinitely starved by continuous high-priority arrivals.
3. **Queue Inspection (`[QUEUE]`)**: Logs the current ready-queue size and priority-ordered waiting tasks.
4. **CPU Dispatch (`[DISPATCH]` / `[CPU] IDLE`)**: Calls `heap.extract_max()` to dispatch the highest-priority task (or logs an idle tick if the queue is empty).
5. **Summary Report**: Prints a final table showing execution order, dispatch tick, arrival tick, initial vs. effective priority, wait time, and aggregate metrics.

---

## How to Run

Run commands from inside the `task3_task_scheduler` directory (or reference its path from the repository root):

### 1. Run the OS Scheduler Simulation

```bash
cd task3_task_scheduler
python scheduler_sim.py
```

Optional flag to compare behavior without starvation aging:

```bash
python scheduler_sim.py --no-aging
```

### 2. Run Interactive CLI Mode

```bash
python scheduler_sim.py --interactive
```

Supported interactive commands:
- `insert <priority> <task_id> <task_name>` (or `insert` for guided prompts)
- `extract-max`
- `peek`
- `increase-key <task_id> <new_priority>`
- `view`
- `help` / `quit`

### 3. Run the Unit Test Suite

```bash
cd task3_task_scheduler
python -m unittest test_scheduler.py -v
```

Or run directly:

```bash
python test_scheduler.py -v
```
