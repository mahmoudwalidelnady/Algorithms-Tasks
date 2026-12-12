"""Sorting Benchmark Lab (Task 2).

Implements clean, from-scratch versions of Insertion Sort, Merge Sort, and
Randomized Quick Sort alongside Python's built-in `sorted()` (Timsort),
benchmarks them across input sizes from n = 1,000 to n = 1,000,000 across
Sorted, Reversed, and Random distributions, exports results to
`benchmark_results.csv`, and generates a 1x3 log-log comparison figure
`benchmark_plots.png`.
"""

from __future__ import annotations

import argparse
import csv
import gc
from pathlib import Path
import random
import statistics
import sys
import time
from typing import Callable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

# Safely raise recursion limit so Quick Sort never hits Python's default 1000
# frame limit on large inputs (randomized pivot keeps expected depth O(log n)).
SAFE_RECURSION_LIMIT = 1_500_000
if sys.getrecursionlimit() < SAFE_RECURSION_LIMIT:
    sys.setrecursionlimit(SAFE_RECURSION_LIMIT)

SCRIPT_DIR = Path(__file__).resolve().parent
CSV_PATH = SCRIPT_DIR / "benchmark_results.csv"
PLOT_PATH = SCRIPT_DIR / "benchmark_plots.png"

INPUT_SIZES = [1_000, 5_000, 10_000, 25_000, 50_000, 100_000, 500_000, 1_000_000]
DISTRIBUTIONS = ["Sorted", "Reversed", "Random"]
INSERTION_UNSORTED_MAX_N = 25_000
RANDOM_SEED = 42

ALGORITHMS = [
    "Insertion Sort",
    "Merge Sort",
    "Quick Sort",
    "Timsort (sorted())",
]


def insertion_sort(arr: list[int]) -> list[int]:
    """Return a new sorted list using Insertion Sort."""
    a = arr.copy()
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key
    return a


def merge_sort(arr: list[int]) -> list[int]:
    """Return a new sorted list using standard top-down Merge Sort."""
    n = len(arr)
    if n <= 1:
        return arr.copy()

    mid = n // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    return _merge(left, right)


def _merge(left: list[int], right: list[int]) -> list[int]:
    """Merge two sorted lists into a single sorted list."""
    merged: list[int] = []
    append = merged.append
    i = 0
    j = 0
    len_left = len(left)
    len_right = len(right)

    while i < len_left and j < len_right:
        if left[i] <= right[j]:
            append(left[i])
            i += 1
        else:
            append(right[j])
            j += 1

    if i < len_left:
        merged.extend(left[i:])
    if j < len_right:
        merged.extend(right[j:])

    return merged


def quick_sort(arr: list[int], rng: random.Random | None = None) -> list[int]:
    """Return a new sorted list using Randomized Quick Sort (Hoare partition)."""
    a = arr.copy()
    if len(a) <= 1:
        return a
    prng = rng if rng is not None else random.Random(RANDOM_SEED)
    _quick_sort_inplace(a, 0, len(a) - 1, prng)
    return a


def _quick_sort_inplace(
    arr: list[int], low: int, high: int, rng: random.Random
) -> None:
    """Sort `arr[low..high]` in-place with randomized pivot selection."""
    if low < high:
        split = _hoare_partition(arr, low, high, rng)
        _quick_sort_inplace(arr, low, split, rng)
        _quick_sort_inplace(arr, split + 1, high, rng)


def _hoare_partition(
    arr: list[int], low: int, high: int, rng: random.Random
) -> int:
    """Partition `arr[low..high]` around a randomly chosen pivot.

    Swapping the chosen pivot into `arr[low]` guarantees `low <= j < high`,
    preventing infinite recursion even when duplicates or extremes are present.
    """
    pivot_idx = rng.randint(low, high)
    arr[low], arr[pivot_idx] = arr[pivot_idx], arr[low]
    pivot = arr[low]

    i = low - 1
    j = high + 1
    while True:
        i += 1
        while arr[i] < pivot:
            i += 1
        j -= 1
        while arr[j] > pivot:
            j -= 1
        if i >= j:
            return j
        arr[i], arr[j] = arr[j], arr[i]


def timsort_builtin(arr: list[int]) -> list[int]:
    """Return a new sorted list using Python's built-in `sorted()` (Timsort)."""
    return sorted(arr)


def generate_input(n: int, distribution: str, rng: random.Random) -> list[int]:
    """Generate a list of `n` integers for the specified distribution."""
    if distribution == "Sorted":
        return list(range(n))
    if distribution == "Reversed":
        return list(range(n, 0, -1))
    if distribution == "Random":
        return [rng.randint(0, n * 10) for _ in range(n)]
    raise ValueError(f"Unknown distribution: {distribution}")


def verify_algorithms() -> None:
    """Verify correctness of all sorting implementations on edge & random cases."""
    rng = random.Random(12345)
    test_cases: list[list[int]] = [
        [],
        [42],
        [2, 1],
        [5, 5, 5, 5, 5],
        [3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5],
    ]
    for size in (10, 100, 1_500):
        for dist in DISTRIBUTIONS:
            test_cases.append(generate_input(size, dist, rng))

    sorters: dict[str, Callable[[list[int]], list[int]]] = {
        "Insertion Sort": insertion_sort,
        "Merge Sort": merge_sort,
        "Quick Sort": lambda xs: quick_sort(xs, random.Random(RANDOM_SEED)),
        "Timsort (sorted())": timsort_builtin,
    }

    for case in test_cases:
        expected = sorted(case)
        snapshot = case.copy()
        for name, fn in sorters.items():
            result = fn(case)
            assert result == expected, f"{name} produced incorrect output (n={len(case)})"
            assert case == snapshot, f"{name} mutated caller input list"


def trials_for_case(algorithm: str, n: int, distribution: str) -> int:
    """Choose trial count to balance measurement stability and runtime."""
    if algorithm == "Insertion Sort" and distribution != "Sorted" and n >= 25_000:
        return 1
    if n <= 10_000:
        return 3
    if n <= 100_000:
        return 2
    return 1


def should_skip_insertion_sort(algorithm: str, distribution: str, n: int) -> bool:
    """Cap Insertion Sort at n = 25,000 on unsorted inputs to avoid O(n^2) timeouts."""
    return (
        algorithm == "Insertion Sort"
        and distribution in ("Reversed", "Random")
        and n > INSERTION_UNSORTED_MAX_N
    )


def run_benchmarks() -> list[dict[str, str | int]]:
    """Run all benchmarks and return structured rows for CSV and plotting."""
    rows: list[dict[str, str | int]] = []
    data_rng = random.Random(RANDOM_SEED)

    sorters: dict[str, Callable[[list[int]], list[int]]] = {
        "Insertion Sort": insertion_sort,
        "Merge Sort": merge_sort,
        "Quick Sort": lambda xs: quick_sort(xs, random.Random(RANDOM_SEED)),
        "Timsort (sorted())": timsort_builtin,
    }

    for n in INPUT_SIZES:
        for dist in DISTRIBUTIONS:
            base_data = generate_input(n, dist, data_rng)
            for algo in ALGORITHMS:
                if should_skip_insertion_sort(algo, dist, n):
                    print(f"[SKIP] {algo:<18} | {dist:<8} | n={n:>9,} -> N/A (> {INSERTION_UNSORTED_MAX_N:,})")
                    rows.append(
                        {
                            "algorithm": algo,
                            "distribution": dist,
                            "n": n,
                            "trials": 0,
                            "time_seconds": "N/A",
                            "status": "Skipped (O(n^2) cap)",
                        }
                    )
                    continue

                n_trials = trials_for_case(algo, n, dist)
                fn = sorters[algo]
                durations: list[float] = []

                gc_was_enabled = gc.isenabled()
                gc.disable()
                try:
                    for _ in range(n_trials):
                        start = time.perf_counter()
                        result = fn(base_data)
                        elapsed = time.perf_counter() - start
                        durations.append(elapsed)
                        if len(result) != n:
                            raise AssertionError(f"Length mismatch for {algo} at n={n}")
                finally:
                    if gc_was_enabled:
                        gc.enable()
                    gc.collect()

                mean_time = statistics.fmean(durations)
                print(
                    f"[DONE] {algo:<18} | {dist:<8} | n={n:>9,} | "
                    f"trials={n_trials} | {mean_time:.6f} s"
                )
                rows.append(
                    {
                        "algorithm": algo,
                        "distribution": dist,
                        "n": n,
                        "trials": n_trials,
                        "time_seconds": f"{mean_time:.8f}",
                        "status": "OK",
                    }
                )

    return rows


def save_csv(rows: list[dict[str, str | int]], path: Path) -> None:
    """Write benchmark rows to CSV."""
    fieldnames = ["algorithm", "distribution", "n", "trials", "time_seconds", "status"]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def plot_results(rows: list[dict[str, str | int]], path: Path) -> None:
    """Generate a high-resolution 1x3 log-log subplot comparing all 4 algorithms."""
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.labelsize": 10.5,
            "legend.fontsize": 9,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
        }
    )

    styles = {
        "Insertion Sort": {"color": "#d62728", "marker": "o", "linestyle": "-", "linewidth": 2.2},
        "Merge Sort": {"color": "#1f77b4", "marker": "s", "linestyle": "-", "linewidth": 2.0},
        "Quick Sort": {"color": "#2ca02c", "marker": "^", "linestyle": "--", "linewidth": 2.0},
        "Timsort (sorted())": {"color": "#9467bd", "marker": "D", "linestyle": "-", "linewidth": 2.2},
    }

    fig, axes = plt.subplots(1, 3, figsize=(18, 5.8), sharey=True)

    # Collect valid positive times to determine shared y-limits cleanly
    all_times = [
        float(r["time_seconds"])
        for r in rows
        if r["time_seconds"] != "N/A" and float(r["time_seconds"]) > 0
    ]
    y_min = min(all_times) * 0.5
    y_max = max(all_times) * 3.5

    for ax, dist in zip(axes, DISTRIBUTIONS):
        dist_rows = [r for r in rows if r["distribution"] == dist]

        for algo in ALGORITHMS:
            algo_rows = [
                r
                for r in dist_rows
                if r["algorithm"] == algo and r["time_seconds"] != "N/A"
            ]
            ns = [int(r["n"]) for r in algo_rows]
            ts = [float(r["time_seconds"]) for r in algo_rows]
            ax.plot(ns, ts, label=algo, markersize=5.5, **styles[algo])

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(750, 1_400_000)
        ax.set_ylim(y_min, y_max)
        ax.grid(True, which="major", linestyle="-", linewidth=0.6, alpha=0.35)
        ax.grid(True, which="minor", linestyle=":", linewidth=0.4, alpha=0.2)
        ax.set_title(f"{dist} Input", fontweight="bold", pad=10)
        ax.set_xlabel("Input Size (n) [log scale]")

        ax.xaxis.set_major_locator(ticker.LogLocator(base=10.0, numticks=8))

        # Annotate key complexity behaviors per distribution
        if dist == "Sorted":
            ins_last = [
                r for r in dist_rows if r["algorithm"] == "Insertion Sort" and int(r["n"]) == 1_000_000
            ]
            tim_last = [
                r for r in dist_rows if r["algorithm"] == "Timsort (sorted())" and int(r["n"]) == 1_000_000
            ]
            if ins_last:
                ins_y = float(ins_last[0]["time_seconds"])
                ax.annotate(
                    "Insertion Sort: O(n)",
                    xy=(1_000_000, ins_y),
                    xytext=(65_000, ins_y * 0.30),
                    arrowprops=dict(arrowstyle="->", color="#d62728", lw=1.0),
                    fontsize=8.5,
                    color="#d62728",
                    fontweight="bold",
                )
            if tim_last:
                tim_y = float(tim_last[0]["time_seconds"])
                ax.annotate(
                    "Timsort: O(n) in C",
                    xy=(1_000_000, tim_y),
                    xytext=(95_000, tim_y * 0.015),
                    arrowprops=dict(arrowstyle="->", color="#9467bd", lw=1.0),
                    fontsize=8.5,
                    color="#9467bd",
                    fontweight="bold",
                )
        else:
            ins_cap = [
                r
                for r in dist_rows
                if r["algorithm"] == "Insertion Sort" and int(r["n"]) == INSERTION_UNSORTED_MAX_N
            ]
            if ins_cap:
                cap_y = float(ins_cap[0]["time_seconds"])
                ax.axvline(
                    INSERTION_UNSORTED_MAX_N,
                    color="#d62728",
                    linestyle=":",
                    linewidth=1.1,
                    alpha=0.65,
                )
                ax.annotate(
                    "O(n²) capped at\nn = 25,000",
                    xy=(INSERTION_UNSORTED_MAX_N, cap_y),
                    xytext=(48_000, cap_y * 0.45),
                    arrowprops=dict(arrowstyle="->", color="#d62728", lw=1.0),
                    fontsize=8.5,
                    color="#d62728",
                    fontweight="bold",
                )

            merge_last = [
                r for r in dist_rows if r["algorithm"] == "Merge Sort" and int(r["n"]) == 1_000_000
            ]
            if merge_last:
                merge_y = float(merge_last[0]["time_seconds"])
                ax.annotate(
                    "O(n log n)\n(Python)",
                    xy=(1_000_000, merge_y),
                    xytext=(220_000, merge_y * 2.8),
                    arrowprops=dict(arrowstyle="->", color="#1f77b4", lw=1.0),
                    fontsize=8.5,
                    color="#1f77b4",
                )

    axes[0].set_ylabel("Execution Time (seconds) [log scale]")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.94),
        ncol=4,
        frameon=True,
        fancybox=True,
        shadow=False,
    )
    fig.suptitle(
        "Sorting Benchmark Lab: Empirical Runtime Scaling (n = 1,000 to 1,000,000)",
        fontsize=14,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.87))
    fig.savefig(path, dpi=300)
    plt.close(fig)


def load_csv(path: Path) -> list[dict[str, str | int]]:
    """Load previously recorded benchmark rows from CSV."""
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [
            {
                "algorithm": row["algorithm"],
                "distribution": row["distribution"],
                "n": int(row["n"]),
                "trials": int(row["trials"]),
                "time_seconds": row["time_seconds"],
                "status": row["status"],
            }
            for row in reader
        ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Sorting Benchmark Lab")
    parser.add_argument(
        "--plot-only",
        action="store_true",
        help="Regenerate benchmark_plots.png from existing benchmark_results.csv",
    )
    args = parser.parse_args()

    if args.plot_only:
        rows = load_csv(CSV_PATH)
        plot_results(rows, PLOT_PATH)
        print(f"Regenerated benchmark plots from {CSV_PATH} -> {PLOT_PATH}")
        return

    print("Verifying sorting implementations...")
    verify_algorithms()
    print("All correctness checks passed.\n")

    print("Running benchmarks (n = 1,000 to 1,000,000)...")
    rows = run_benchmarks()

    save_csv(rows, CSV_PATH)
    print(f"\nSaved benchmark results to {CSV_PATH}")

    plot_results(rows, PLOT_PATH)
    print(f"Saved benchmark plots to {PLOT_PATH}")


if __name__ == "__main__":
    main()
