# Task 4: Word Ladder Shortest Path with BFS

A pure-Python **Word Ladder** solver that models a dictionary as an unweighted graph and uses **Breadth-First Search (BFS)** with **wildcard intermediate pattern indexing** to find guaranteed shortest single-letter transformation sequences.

## Project Structure

- [`words.txt`](words.txt) — Comprehensive dictionary of 28,743 valid 3-, 4-, 5-, and 6-letter English words (sourced from the standard ENABLE1 word list).
- [`word_ladder.py`](word_ladder.py) — `WordLadderSolver` using wildcard pattern indexing and `collections.deque` BFS, built-in offline fallback dictionary generator, CLI mode (`--start`, `--end`, `--dict`), and classic demo runner.
- [`test_word_ladder.py`](test_word_ladder.py) — `unittest` verification suite covering shortest-path optimality, unreachable pairs, mismatched lengths, identical endpoints, invalid inputs, fallback dictionary generation, and CLI behavior.
- [`README.md`](README.md) — Algorithm explanation, complexity analysis, and usage guide.

---

## Why BFS Guarantees the Shortest Path

In the Word Ladder problem, each valid dictionary word is a **vertex**, and an **unweighted undirected edge** connects two words of equal length whenever they differ by exactly one character (Hamming distance $= 1$).

Because every transformation step has uniform weight $1$, the length of any transformation sequence equals the number of edges traversed. **Breadth-First Search (BFS)** explores vertices in strictly non-decreasing order of distance (depth) from `start_word`:

1. Depth $0$: `start_word`
2. Depth $1$: all words $1$ letter away from `start_word`
3. Depth $2$: all unvisited words $1$ letter away from depth-$1$ words
4. And so on, level by level.

When BFS encounters `end_word` for the first time (marking nodes visited immediately upon enqueuing), no shorter path can possibly exist because every path of smaller depth has already been completely explored.

To keep memory overhead small, the solver stores a `parent` dictionary (`neighbor -> current`) rather than copying the full path list into every queue entry, and reconstructs the shortest path once at the end by walking parent pointers backward from `end_word` to `start_word`.

---

## Wildcard Pattern Adjacency Optimization

A naive graph builder compares every pair of words $(u, v)$ in the dictionary to check whether they differ by 1 character, taking $O(N^2 \cdot L)$ time for $N$ words of length $L$. For $N \approx 28{,}743$, $N^2$ is over $800$ million comparisons.

Instead, `WordLadderSolver` indexes **wildcard intermediate patterns** by replacing each character position $i \in [0, L)$ with `*`:

For example, the word `"hot"` produces three patterns:

- `*ot` $\rightarrow$ `["cot", "dot", "got", "hot", "jot", "lot", ...]`
- `h*t` $\rightarrow$ `["hat", "het", "hit", "hot", "hut"]`
- `ho*` $\rightarrow$ `["hob", "hod", "hoe", "hog", "hop", "hot", "how"]`

Two words are adjacent if and only if they share at least one wildcard pattern. During BFS, looking up all 1-letter neighbors of a word simply iterates over its $L$ patterns in the hash map rather than scanning the entire dictionary.

---

## Time & Space Complexity

Let $N$ be the number of words in the dictionary and $L$ be the length of the words ($L \le 6$ here).

| Phase | Naive Pairwise | Wildcard Pattern + BFS | Notes |
|---|---|---|---|
| **Graph / Index Construction** | $O(N^2 \cdot L)$ | $O(N \cdot L^2)$ | Each of $N$ words generates $L$ wildcard strings of length $L$. |
| **BFS Traversal** | $O(N^2 \cdot L)$ | $O(N \cdot L^2 + E)$ | Each visited word checks $L$ patterns of length $L$; each bucket edge is inspected at most twice. |
| **Path Reconstruction** | — | $O(D)$ | Walks `parent` pointers over shortest path of length $D \le N$. |
| **Space Complexity** | $O(N + E)$ | $O(N \cdot L^2)$ | Pattern dictionary stores $N \cdot L$ string references of length $L$, plus $O(N)$ for `queue` and `parent`. |

Because $L$ is small and bounded, $O(N \cdot L^2)$ scales linearly with the dictionary size $N$.

---

## Edge Cases Handled

- **Word not in dictionary**: Raises `ValueError` identifying whether the start or end word is missing.
- **Mismatched word lengths**: Raises `ValueError` because single-character substitutions cannot change word length.
- **Identical start and end word**: Immediately returns `[word]` with `0` transformation steps (after verifying the word is in the dictionary).
- **Unreachable target word**: Returns `None` (`No valid transformation path found`) cleanly once the connected component is exhausted.
- **Offline resilience**: If `words.txt` is missing when running with the default dictionary path, `WordLadderSolver.from_file()` falls back to the built-in offline word generator (`generate_fallback_dictionary()`).

---

## How to Run

Run commands from inside `task4_word_ladder`:

### 1. Run Built-in Classic Demo

```bash
cd task4_word_ladder
python word_ladder.py
```

(Or pass `--demo` explicitly.)

### 2. Query a Custom Word Pair via CLI

```bash
python word_ladder.py --start hit --end cog
python word_ladder.py --start stone --end money --dict words.txt
```

### 3. Run the Unit Tests

```bash
python -m unittest test_word_ladder.py -v
```
