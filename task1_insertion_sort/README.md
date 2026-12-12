# Empirical Analysis of Insertion Sort

This project implements and benchmarks **Insertion Sort** (instrumented to record exact element comparisons and shifts) alongside a standard **Merge Sort** baseline across sorted, reverse-sorted, and random input distributions for sizes `n = 100` to `n = 5,000`.

## Project Files

- `insertion_sort_analysis.py` — Clean from-scratch implementations of instrumented Insertion Sort and Merge Sort, automated benchmark harness (`time.perf_counter()`), CSV exporter, and Matplotlib plotting pipeline.
- `benchmark_results.csv` — Averaged benchmark metrics (mean/std execution time, mean comparisons, mean shifts) across 5 trials per `(algorithm, distribution, n)`.
- `plots.png` — Multi-panel publication-quality figure showing runtime curves, normalized asymptotic fits ($O(n)$ and $O(n^2)$), operation counts, and Insertion Sort vs. Merge Sort runtime on random inputs.
- `report.md` — One-page academic summary report covering methodology, theoretical vs. empirical findings, and Insertion Sort vs. Merge Sort comparison.

## Setup & Installation

Requires Python 3.10+ with `matplotlib` and `numpy`:

```bash
pip install matplotlib numpy
```

## Running the Benchmarks

From inside the `task1_insertion_sort` directory:

```bash
python insertion_sort_analysis.py
```

The script will:
1. Verify sorting correctness and exact comparison/shift counts on small test cases.
2. Run 5 benchmark trials for each input size (`n = 100` and `n = 250, 500, ..., 5,000`) across `sorted`, `reverse_sorted`, and `random` inputs.
3. Write all aggregated measurements to `benchmark_results.csv`.
4. Generate and save the 3-panel figure to `plots.png`.
