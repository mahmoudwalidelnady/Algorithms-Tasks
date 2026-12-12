"""Empirical Analysis of Insertion Sort vs. Merge Sort.

Implements instrumented Insertion Sort (counting element comparisons and shifts)
and standard Merge Sort, benchmarks both across input sizes n = 100..5000 under
sorted, reverse-sorted, and random distributions, exports metrics to
`benchmark_results.csv`, and generates a multi-panel figure `plots.png`.
"""

from __future__ import annotations

import csv
import gc
from pathlib import Path
import random
import statistics
import time
from typing import Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SCRIPT_DIR = Path(__file__).resolve().parent
CSV_PATH = SCRIPT_DIR / "benchmark_results.csv"
PLOT_PATH = SCRIPT_DIR / "plots.png"

INPUT_SIZES = [100, *range(250, 5001, 250)]
TRIALS = 5
RANDOM_SEED = 42


def insertion_sort(arr: list[int]) -> tuple[int, int]:
    """Sort `arr` in-place using Insertion Sort.

    Returns:
        (comparisons, shifts): exact count of element-to-key comparisons and
        element right-shifts performed during sorting.
    """
    comparisons = 0
    shifts = 0

    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if arr[j] > key:
                arr[j + 1] = arr[j]
                shifts += 1
                j -= 1
            else:
                break
        if j + 1 != i:
            arr[j + 1] = key

    return comparisons, shifts


def merge_sort(arr: list[int]) -> list[int]:
    """Return a newly sorted list using standard top-down Merge Sort."""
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
    i = 0
    j = 0
    len_left = len(left)
    len_right = len(right)

    while i < len_left and j < len_right:
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    if i < len_left:
        merged.extend(left[i:])
    if j < len_right:
        merged.extend(right[j:])

    return merged


def generate_input(n: int, distribution: str, rng: random.Random) -> list[int]:
    """Generate an input list of size `n` for the requested distribution."""
    if distribution == "sorted":
        return list(range(n))
    if distribution == "reverse_sorted":
        return list(range(n, 0, -1))
    if distribution == "random":
        return [rng.randint(0, n * 10) for _ in range(n)]
    raise ValueError(f"Unknown distribution: {distribution}")


def verify_implementations() -> None:
    """Sanity-check sorting correctness and exact operation counts."""
    rng = random.Random(123)
    for size in (0, 1, 2, 10, 50):
        for dist in ("sorted", "reverse_sorted", "random"):
            data = generate_input(size, dist, rng)
            expected = sorted(data)

            ins_data = data.copy()
            comps, shifts = insertion_sort(ins_data)
            assert ins_data == expected, f"Insertion Sort failed on {dist}, n={size}"

            ms_data = merge_sort(data)
            assert ms_data == expected, f"Merge Sort failed on {dist}, n={size}"

            if dist == "sorted" and size > 0:
                assert comps == size - 1 and shifts == 0
            elif dist == "reverse_sorted" and size > 0:
                expected_ops = size * (size - 1) // 2
                assert comps == expected_ops and shifts == expected_ops


def benchmark_case(
    algorithm: str,
    n: int,
    distribution: str,
    trials: int,
    rng: random.Random,
    inner_repeats: int = 1,
) -> dict[str, float | int | str]:
    """Benchmark a single (algorithm, distribution, n) configuration."""
    times: list[float] = []
    comparisons_list: list[int] = []
    shifts_list: list[int] = []

    for _ in range(trials):
        base_data = generate_input(n, distribution, rng)

        if algorithm == "insertion_sort":
            copies = [base_data.copy() for _ in range(inner_repeats)]
            was_gc_enabled = gc.isenabled()
            gc.disable()
            try:
                start = time.perf_counter()
                for buf in copies:
                    comps, shifts = insertion_sort(buf)
                elapsed = (time.perf_counter() - start) / inner_repeats
            finally:
                if was_gc_enabled:
                    gc.enable()
            times.append(elapsed)
            comparisons_list.append(comps)
            shifts_list.append(shifts)
        elif algorithm == "merge_sort":
            was_gc_enabled = gc.isenabled()
            gc.disable()
            try:
                start = time.perf_counter()
                for _ in range(inner_repeats):
                    _ = merge_sort(base_data)
                elapsed = (time.perf_counter() - start) / inner_repeats
            finally:
                if was_gc_enabled:
                    gc.enable()
            times.append(elapsed)
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")

    return {
        "algorithm": algorithm,
        "distribution": distribution,
        "n": n,
        "trials": trials,
        "mean_time_sec": statistics.mean(times),
        "std_time_sec": statistics.stdev(times) if len(times) > 1 else 0.0,
        "mean_comparisons": (
            statistics.mean(comparisons_list) if comparisons_list else ""
        ),
        "mean_shifts": statistics.mean(shifts_list) if shifts_list else "",
    }


def run_benchmarks() -> list[dict[str, float | int | str]]:
    """Run all Insertion Sort and Merge Sort benchmarks and return rows."""
    rng = random.Random(RANDOM_SEED)
    distributions = ("sorted", "reverse_sorted", "random")
    rows: list[dict[str, float | int | str]] = []

    # Warm-up run to stabilize interpreter caches before timed measurements.
    warm = list(range(200, 0, -1))
    insertion_sort(warm)
    merge_sort(list(range(200, 0, -1)))

    for n in INPUT_SIZES:
        for dist in distributions:
            # Sorted insertion sort is O(n), so repeat inside timer for clean resolution.
            repeats = 100 if dist == "sorted" else 1
            row = benchmark_case("insertion_sort", n, dist, TRIALS, rng, repeats)
            rows.append(row)

        # Baseline Merge Sort on random inputs (and sorted/reverse for completeness).
        for dist in distributions:
            repeats = 5 if n <= 1000 else 1
            row = benchmark_case("merge_sort", n, dist, TRIALS, rng, repeats)
            rows.append(row)

        ins_rand = next(
            r for r in rows
            if r["algorithm"] == "insertion_sort"
            and r["distribution"] == "random"
            and r["n"] == n
        )
        ins_rev = next(
            r for r in rows
            if r["algorithm"] == "insertion_sort"
            and r["distribution"] == "reverse_sorted"
            and r["n"] == n
        )
        ms_rand = next(
            r for r in rows
            if r["algorithm"] == "merge_sort"
            and r["distribution"] == "random"
            and r["n"] == n
        )
        print(
            f"n={n:4d} | Ins(rand)={float(ins_rand['mean_time_sec'])*1e3:7.2f} ms | "
            f"Ins(rev)={float(ins_rev['mean_time_sec'])*1e3:7.2f} ms | "
            f"Merge(rand)={float(ms_rand['mean_time_sec'])*1e3:6.2f} ms",
            flush=True,
        )

    return rows


def save_csv(rows: list[dict[str, float | int | str]], path: Path) -> None:
    """Write benchmark results to a clean CSV file."""
    fieldnames = [
        "algorithm",
        "distribution",
        "n",
        "trials",
        "mean_time_sec",
        "std_time_sec",
        "mean_comparisons",
        "mean_shifts",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            formatted = dict(row)
            formatted["mean_time_sec"] = f"{float(row['mean_time_sec']):.8f}"
            formatted["std_time_sec"] = f"{float(row['std_time_sec']):.8f}"
            if row["mean_comparisons"] != "":
                formatted["mean_comparisons"] = f"{float(row['mean_comparisons']):.2f}"
            if row["mean_shifts"] != "":
                formatted["mean_shifts"] = f"{float(row['mean_shifts']):.2f}"
            writer.writerow(formatted)


def _extract_series(
    rows: list[dict[str, float | int | str]],
    algorithm: str,
    distribution: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Extract sorted NumPy arrays (n, time_ms, std_ms, comps, shifts) for a series."""
    filtered = sorted(
        (
            r for r in rows
            if r["algorithm"] == algorithm and r["distribution"] == distribution
        ),
        key=lambda r: int(r["n"]),
    )
    n_vals = np.array([int(r["n"]) for r in filtered], dtype=float)
    time_ms = np.array([float(r["mean_time_sec"]) * 1e3 for r in filtered], dtype=float)
    std_ms = np.array([float(r["std_time_sec"]) * 1e3 for r in filtered], dtype=float)
    comps = np.array(
        [float(r["mean_comparisons"]) if r["mean_comparisons"] != "" else np.nan for r in filtered],
        dtype=float,
    )
    shifts = np.array(
        [float(r["mean_shifts"]) if r["mean_shifts"] != "" else np.nan for r in filtered],
        dtype=float,
    )
    return n_vals, time_ms, std_ms, comps, shifts


def generate_plots(rows: list[dict[str, float | int | str]], path: Path) -> None:
    """Create a 3-panel publication-quality figure and save it to `path`."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "legend.fontsize": 8.5,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "axes.spines.top": False,
        }
    )

    n_sorted, t_sorted, std_sorted, c_sorted, s_sorted = _extract_series(
        rows, "insertion_sort", "sorted"
    )
    n_rev, t_rev, std_rev, c_rev, s_rev = _extract_series(
        rows, "insertion_sort", "reverse_sorted"
    )
    n_rand, t_rand, std_rand, c_rand, s_rand = _extract_series(
        rows, "insertion_sort", "random"
    )
    n_ms, t_ms, std_ms, _, _ = _extract_series(rows, "merge_sort", "random")

    fig, axes = plt.subplots(1, 3, figsize=(18.5, 5.6), dpi=220)
    fig.patch.set_facecolor("white")

    colors = {
        "sorted": "#2ca02c",
        "random": "#1f77b4",
        "reverse": "#d62728",
        "merge": "#ff7f0e",
    }

    # --- Subplot 1: Execution Time vs Input Size (n) ---
    ax1 = axes[0]
    ax1.plot(
        n_rev, t_rev, color=colors["reverse"], marker="o", markersize=3.5,
        linewidth=2.0, label="Reverse-sorted (Worst Case)"
    )
    ax1.fill_between(
        n_rev, np.maximum(t_rev - std_rev, 0), t_rev + std_rev,
        color=colors["reverse"], alpha=0.14
    )

    ax1.plot(
        n_rand, t_rand, color=colors["random"], marker="s", markersize=3.5,
        linewidth=2.0, label="Random (Average Case)"
    )
    ax1.fill_between(
        n_rand, np.maximum(t_rand - std_rand, 0), t_rand + std_rand,
        color=colors["random"], alpha=0.14
    )

    ax1.plot(
        n_sorted, t_sorted, color=colors["sorted"], marker="^", markersize=3.5,
        linewidth=2.0, label="Sorted (Best Case)"
    )
    ax1.set_title("Execution Time vs. Input Size (n)")
    ax1.set_xlabel("Input Size (n)")
    ax1.set_ylabel("Mean Execution Time (ms)")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(loc="upper left", frameon=True, framealpha=0.92)
    ax1.spines["right"].set_visible(False)

    # --- Subplot 2: Normalized Empirical Curves vs Theoretical O(n) & O(n^2) ---
    ax2 = axes[1]
    n_max = n_rev[-1]
    theo_linear = n_rev / n_max
    theo_quad = (n_rev / n_max) ** 2

    ax2.plot(
        n_rev, theo_quad, color="#222222", linestyle="--", linewidth=2.2,
        label=r"Theoretical $O(n^2)$: $(n / n_{\max})^2$"
    )
    ax2.plot(
        n_rev, theo_linear, color="#666666", linestyle=":", linewidth=2.2,
        label=r"Theoretical $O(n)$: $n / n_{\max}$"
    )
    ax2.plot(
        n_rev, t_rev / t_rev[-1], color=colors["reverse"], marker="o",
        markersize=3.2, linewidth=1.7, alpha=0.88, label="Empirical Reverse-sorted"
    )
    ax2.plot(
        n_rand, t_rand / t_rand[-1], color=colors["random"], marker="s",
        markersize=3.2, linewidth=1.7, alpha=0.88, label="Empirical Random"
    )
    ax2.plot(
        n_sorted, t_sorted / t_sorted[-1], color=colors["sorted"], marker="^",
        markersize=3.2, linewidth=1.7, alpha=0.88, label="Empirical Sorted"
    )
    ax2.set_title("Normalized Runtime vs. Asymptotic Bounds")
    ax2.set_xlabel("Input Size (n)")
    ax2.set_ylabel(r"Normalized Time ($T(n) / T(n_{\max})$)")
    ax2.set_ylim(-0.04, 1.08)
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.legend(loc="upper left", frameon=True, framealpha=0.92)
    ax2.spines["right"].set_visible(False)

    # --- Subplot 3: Comparisons & Shifts + Merge Sort Baseline ---
    ax3 = axes[2]
    ax3_time = ax3.twinx()

    l1 = ax3.plot(
        n_rev, c_rev / 1e6, color=colors["reverse"], linewidth=2.0,
        label="Reverse Comparisons & Shifts (left)"
    )
    l2 = ax3.plot(
        n_rand, c_rand / 1e6, color=colors["random"], linewidth=2.0,
        linestyle="-", label="Random Comparisons (left)"
    )
    l3 = ax3.plot(
        n_rand, s_rand / 1e6, color="#9467bd", linewidth=2.0,
        linestyle="--", label="Random Shifts (left)"
    )
    l4 = ax3.plot(
        n_sorted, c_sorted / 1e6, color=colors["sorted"], linewidth=1.8,
        linestyle="-.", label="Sorted Comparisons (left)"
    )

    l5 = ax3_time.plot(
        n_rand, t_rand, color="#17becf", marker="D", markersize=3.0,
        linewidth=1.8, linestyle=":", label="Insertion Sort Time, Random (right)"
    )
    l6 = ax3_time.plot(
        n_ms, t_ms, color=colors["merge"], marker="P", markersize=4.0,
        linewidth=2.2, label="Merge Sort Time, Random (right)"
    )

    ax3.set_title("Operations Count & Merge Sort Comparison")
    ax3.set_xlabel("Input Size (n)")
    ax3.set_ylabel("Operation Count (Millions)")
    ax3_time.set_ylabel("Random-Input Runtime (ms)")
    ax3.set_ylim(-0.6, 13.8)
    ax3_time.set_ylim(-45, max(t_rand) * 1.32)
    ax3.grid(True, linestyle="--", alpha=0.35)

    # Annotate the n=5000 Merge Sort vs Insertion Sort speedup on random inputs.
    speedup = t_rand[-1] / t_ms[-1]
    ax3_time.annotate(
        f"n=5,000: {t_ms[-1]:.1f} ms\n({speedup:.0f}x faster than Ins.)",
        xy=(n_ms[-1], t_ms[-1]),
        xytext=(n_ms[-1] - 2050, max(t_rand) * 0.22),
        fontsize=8.0,
        color="#b35300",
        bbox=dict(boxstyle="round,pad=0.25", fc="#fff8f0", ec=colors["merge"], alpha=0.92),
        arrowprops=dict(arrowstyle="->", color=colors["merge"], lw=1.2),
    )

    lines = l1 + l2 + l3 + l4 + l5 + l6
    labels = [line.get_label() for line in lines]
    ax3.legend(
        lines, labels, loc="upper left", frameon=True, framealpha=0.92, fontsize=7.8
    )

    fig.suptitle(
        "Empirical Performance Analysis of Insertion Sort (n = 100 to 5,000, 5 Trials/Point)",
        fontsize=13.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(path, dpi=220)
    plt.close(fig)


def main() -> None:
    """Verify algorithms, run benchmarks, export CSV, and save plots."""
    verify_implementations()
    print("Verification passed. Running benchmarks...")
    rows = run_benchmarks()
    save_csv(rows, CSV_PATH)
    print(f"Saved benchmark metrics to: {CSV_PATH}")
    generate_plots(rows, PLOT_PATH)
    print(f"Saved multi-panel figure to: {PLOT_PATH}")


if __name__ == "__main__":
    main()
