# Empirical Analysis of Insertion Sort

## 1. Methodology & Experimental Setup

We implemented an instrumented in-place **Insertion Sort** (tracking exact element-to-key comparisons and right-shifts) and a standard top-down **Merge Sort** baseline in Python 3.14 ([insertion_sort_analysis.py](insertion_sort_analysis.py)). Both algorithms were verified for sorting correctness and exact operation counts prior to benchmarking.

Experiments spanned 21 input sizes from `n = 100` to `n = 5,000` (`100`, followed by `250` to `5,000` in increments of `250`) across three input distributions generated with a fixed seed (`42`):
- **Sorted (ascending):** `[0, 1, ..., n - 1]` (best case)
- **Reverse-sorted (descending):** `[n, n - 1, ..., 1]` (worst case)
- **Random:** Uniform integers in `[0, 10n]` (average case)

High-resolution wall-clock times were recorded using `time.perf_counter()` with Python garbage collection temporarily disabled during timed sections and averaged over **5 trials** per configuration (using 100 inner repeats for $O(n)$ sorted Insertion Sort and 5 inner repeats for Merge Sort at $n \le 1,000$ to avoid timer-quantization noise). All metrics are exported in [benchmark_results.csv](benchmark_results.csv) and visualized in [plots.png](plots.png).

---

## 2. Empirical Results Summary

| Input Size (`n`) | Ins. Sorted Time (ms) | Ins. Random Time (ms) | Ins. Reverse Time (ms) | Merge Random Time (ms) | Ins. Random Comps / Shifts | Ins. Reverse Comps & Shifts |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **100** | 0.011 | 0.310 | 0.616 | 0.153 | 2,491 / 2,395 | 4,950 |
| **1,000** | 0.145 | 32.55 | 66.25 | 1.655 | 248,984 / 247,991 | 499,500 |
| **2,500** | 0.338 | 199.67 | 409.94 | 4.538 | 1,556,663 / 1,554,171 | 3,123,750 |
| **5,000** | 0.655 | 826.46 | 1,651.10 | 10.212 | 6,271,008 / 6,266,017 | 12,497,500 |

---

## 3. Key Findings & Asymptotic Behavior

1. **Best Case ($\Theta(n)$) on Sorted Inputs:** Each iteration $i \in \{1, \dots, n-1\}$ compares `arr[i - 1] > key` once and immediately exits the inner loop, yielding exactly $n - 1$ comparisons and `0` shifts (`4,999` comparisons and `0` shifts at `n = 5,000`). Scaling `n` by $50\times$ (`100` $\rightarrow$ `5,000`) increased sorted runtime from `0.0111 ms` to `0.6551 ms` ($58.9\times$), closely tracking the theoretical $n / n_{\max}$ reference line in **Subplot 2**.
2. **Worst Case ($\Theta(n^2)$) on Reverse-Sorted Inputs:** Every key must shift past all $i$ previously sorted elements, producing $\sum_{i=1}^{n-1} i = \frac{n(n-1)}{2}$ comparisons and shifts (`12,497,500` each at `n = 5,000`). A $50\times$ input increase produced a $2,679\times$ runtime increase (`0.616 ms` $\rightarrow$ `1,651.10 ms`), matching $50^2 = 2,500\times$ and aligning directly with $(n / n_{\max})^2$ in **Subplot 2**.
3. **Why Shifts Drive Average-Case Cost:** On random inputs, expected inversions equal $\frac{n(n-1)}{4}$ (`6,248,750` theoretical vs. `6,266,016.6` observed shifts at `n = 5,000`, within $0.28\%$), with comparisons exceeding shifts by roughly $n - 1$ (`6,271,008.4` vs. `6,266,016.6`). Because every shift executes an array write (`arr[j + 1] = arr[j]`), index decrement, and subsequent comparison, shift volume dictates runtime: random inputs perform half as many shifts as reverse-sorted inputs and take almost exactly half the runtime (`826.46 ms` vs. `1,651.10 ms`, ratio `0.501`).

---

## 4. Insertion Sort vs. Merge Sort Comparison

| Dimension | Insertion Sort | Merge Sort |
| :--- | :--- | :--- |
| **Time Complexity** | Best: $\Theta(n)$ · Avg/Worst: $\Theta(n^2)$ | Best/Avg/Worst: $\Theta(n \log n)$ |
| **Auxiliary Space** | $O(1)$ (in-place) | $O(n)$ (auxiliary subarrays & merge buffer) |
| **Adaptive / Online** | Yes ($\Theta(n + I)$ for $I$ inversions; online) | No (always divides and merges full subarrays) |

**Empirical Trade-offs:** For random inputs at `n = 5,000`, Merge Sort finishes in **`10.21 ms`** versus **`826.46 ms`** for Insertion Sort (**80.9x faster**), and **161.7x faster** than worst-case Insertion Sort (**Subplot 3**). However, on **sorted** inputs at `n = 5,000`, Insertion Sort finishes in **`0.655 ms`** compared to Merge Sort's **`6.621 ms`** (**10.1x faster**).

**When Insertion Sort is Preferable:** Insertion Sort remains the superior choice for (1) **nearly sorted datasets** with few inversions ($I = O(n)$), (2) **small arrays** where $O(n \log n)$ recursion/allocation overhead outweighs quadratic work (making it the standard base-case subroutine in hybrid sorts like Timsort and Introsort), (3) **strict $O(1)$ memory constraints**, and (4) **online streaming** where elements arrive incrementally.
