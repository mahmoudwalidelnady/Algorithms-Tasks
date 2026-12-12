# Sorting Benchmark Lab (Task 2)

Empirical scaling benchmark comparing three from-scratch Python sorting algorithms (**Insertion Sort**, **Merge Sort**, and **Randomized Quick Sort**) against Python's built-in `sorted()` (**Timsort**) across input sizes from `n = 1,000` to `n = 1,000,000` under **Sorted**, **Reversed**, and **Random** distributions.

## Project Structure

- `sorting_benchmark.py` — Clean, from-scratch implementations of Insertion Sort, Merge Sort, and Randomized Quick Sort alongside `sorted()`, automated correctness verification, `time.perf_counter()` benchmark harness, CSV exporter, and Matplotlib plotting pipeline.
- `benchmark_results.csv` — Recorded benchmark measurements (algorithm, distribution, `n`, trial count, mean execution time in seconds, and status) across all 96 `(algorithm, distribution, n)` combinations.
- `benchmark_plots.png` — High-resolution 1×3 log-log subplot figure comparing runtime scaling across Sorted, Reversed, and Random inputs.
- `README.md` — Documentation of the algorithms, scaling safeguards, empirical findings, and usage instructions.

## Implemented Algorithms

| Algorithm | Implementation Notes | Best | Average | Worst | Extra Space |
|---|---|---|---|---|---|
| **Insertion Sort** | Iterative shift-based sort on a copied list | $O(n)$ | $O(n^2)$ | $O(n^2)$ | $O(n)$ copy (in-place logic) |
| **Merge Sort** | Top-down recursive divide-and-conquer with linear `_merge()` | $O(n \log n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(n)$ |
| **Quick Sort** | In-place Hoare partitioning with randomized pivot selection (`rng.randint(low, high)`) and safely raised `sys.setrecursionlimit` | $O(n \log n)$ | $O(n \log n)$ | $O(n^2)$ (vanishingly rare with random pivot) | $O(\log n)$ expected stack |
| **Timsort (`sorted()`)** | Python's built-in hybrid adaptive merge/insertion sort implemented in C | $O(n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(n)$ |

### Why Randomized Quick Sort & `sys.setrecursionlimit`?

A deterministic Quick Sort that always picks the first or last element as pivot degrades to $O(n^2)$ time and $O(n)$ recursion depth on already **Sorted** or **Reversed** inputs—immediately crashing with `RecursionError` in Python (default limit `1000`). Picking a random pivot (`rng.randint(low, high)`) and swapping it into `arr[low]` before Hoare partitioning keeps expected recursion depth at $O(\log n)$ regardless of input order, while raising `sys.setrecursionlimit` safely ensures the interpreter never hits the default 1,000-frame ceiling on large inputs.

## Why Insertion Sort Is Capped at `n = 25,000` on Unsorted Inputs

On **Reversed** and **Random** inputs, Insertion Sort executes $\Theta(n^2)$ element comparisons and shifts:

- At `n = 25,000`, Insertion Sort already took **40.87 s** on Reversed input and **14.68 s** on Random input.
- Scaling $40\times$ further to `n = 1,000,000` increases quadratic work by roughly $40^2 = 1,600\times$—meaning a single Reversed run at `n = 1,000,000` would take on the order of **~65,000 seconds (~18 hours)**.

To keep the benchmark practical while still demonstrating the full $O(n^2)$ curve up to `n = 25,000`, sizes above `25,000` are skipped and logged as `N/A` (`Skipped (O(n^2) cap)`) for Insertion Sort on Reversed and Random inputs. On **Sorted** inputs, Insertion Sort runs in $O(n)$ best-case time and completes all sizes up to `n = 1,000,000` (taking just **0.141 s** at 1M elements).

## Key Empirical Takeaways

Selected measurements from `benchmark_results.csv`:

| Input Size (`n`) | Distribution | Insertion Sort | Merge Sort | Quick Sort | Timsort (`sorted()`) |
|---:|---|---:|---:|---:|---:|
| 1,000 | Sorted | 0.000108 s | 0.001441 s | 0.001472 s | 0.000012 s |
| 1,000 | Reversed | 0.041594 s | 0.001411 s | 0.001491 s | 0.000012 s |
| 1,000 | Random | 0.021287 s | 0.001841 s | 0.001547 s | 0.000126 s |
| 25,000 | Sorted | 0.008716 s | 0.105793 s | 0.128221 s | 0.000714 s |
| 25,000 | Reversed | 40.865482 s | 0.041477 s | 0.040145 s | 0.000304 s |
| 25,000 | Random | 14.677157 s | 0.058234 s | 0.047015 s | 0.005031 s |
| 1,000,000 | Sorted | 0.141187 s | 1.984062 s | 1.928271 s | 0.013803 s |
| 1,000,000 | Reversed | `N/A` | 2.103175 s | 1.918844 s | 0.015980 s |
| 1,000,000 | Random | `N/A` | 3.503282 s | 2.710383 s | 0.289799 s |

1. **Timsort's $O(n)$ Advantage on Sorted & Reversed Data:**
   Python's `sorted()` detects naturally ascending and strictly descending runs in a single linear scan (reversing descending runs in place) before falling back to merge logic. As a result, sorting `1,000,000` **Reversed** elements took **0.0160 s**—virtually identical to **Sorted** (**0.0138 s**), and over **120× faster** than pure-Python Quick Sort (`1.919 s`) and Merge Sort (`2.103 s`).
2. **Insertion Sort Best-Case vs. Worst-Case Contrast:**
   On `1,000,000` already-sorted elements, Insertion Sort ran in **0.141 s** ($O(n)$), beating pure-Python Merge Sort (`1.984 s`) and Quick Sort (`1.928 s`) by more than an order of magnitude because it performs no recursion or list slicing. On Reversed/Random inputs, however, its $O(n^2)$ slope quickly dominates and crosses above the $O(n \log n)$ curves even below `n = 1,000`.
3. **Pure-Python $O(n \log n)$ vs. C-Level Timsort on Random Inputs:**
   Both Merge Sort and Randomized Quick Sort scale smoothly at $O(n \log n)$ across all three distributions (Quick Sort edges out Merge Sort at `1,000,000` Random elements: `2.710 s` vs `3.503 s` due to lower list-allocation overhead). Even at the same $O(n \log n)$ asymptotic complexity on Random data, `sorted()` (`0.290 s`) is ~9–12× faster because its inner loops run in compiled C without Python bytecode dispatch.

## How to Run

### Requirements

- Python 3.10+
- `matplotlib`

```bash
pip install matplotlib
```

### Execute the Full Benchmark

From inside `task2_sorting_benchmark_lab` (or from the repository root):

```bash
python task2_sorting_benchmark_lab/sorting_benchmark.py
```

This verifies correctness on edge and random cases, runs all benchmarks from `n = 1,000` to `n = 1,000,000`, writes `benchmark_results.csv`, and generates `benchmark_plots.png`.

To regenerate only the plot from an existing `benchmark_results.csv`:

```bash
python task2_sorting_benchmark_lab/sorting_benchmark.py --plot-only
```
