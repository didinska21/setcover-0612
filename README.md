# setcover-0612 — exact minimum set cover, least CPU wins

[![make.fun bounty](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/didinska21/setcover-0612/rank.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/didinska21/setcover-0612/reward.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

A single-file Python program (`main.py`, standard library only) that reads a
batch of exact Set Cover instances and prints, for each one, the minimum
number of given subsets needed to cover the universe `{0..U-1}` — or `-1`
when some element cannot be covered at all. Exact optima only; the ranking
metric is CPU time, so the solver is built to prove optimality fast rather
than to approximate.

This entry serves two make.fun competitions with the same task shape:

- [Exact Set Cover Benchmark (Python)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
  (`u-luna-dev-exact-set-cover-benchmark-python-1efc1918`)
- [Set Cover Blitz — minimum subsets in least time](https://make.fun/c/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
  (`u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499`)

## Input and output

Line 1 is `T`, the number of instances. Each instance starts with `U M`
(universe size, subset count), followed by `M` lines that each start with
`k` and then list `k` element indices in `[0, U-1]`. The answer is one
integer per instance, in order.

Under the make.fun grader the batch arrives as the single `.in` file in the
input directory (`MAKEFUN_INPUT_DIR`, default `/input`) and the answers are
written to the output directory (`MAKEFUN_OUTPUT_DIR`, default `/output`)
under the same file stem with a `.out` suffix. Run by hand with no input
file present, the program reads the batch from standard input and writes
the answers to standard output:

```bash
printf '2\n5 4\n3 0 1 2\n2 2 3\n2 3 4\n3 0 2 4\n4 3\n2 0 1\n2 1 2\n1 0\n' | python3 main.py
# 2
# -1
```

## How it solves

Everything is bitmask arithmetic on Python ints. Per instance:

1. **Reduce.** Duplicate and empty subsets are dropped, uncoverable
   instances answer `-1` immediately, and dominated subsets (contained in
   another kept subset) are removed after one size sort.
2. **Relabel.** Elements are renumbered rarest-first, so the lowest
   uncovered bit is always a scarce element with few covering sets — the
   cheapest, most constraining branch point.
3. **Bound.** The lower bound is `ceil(U / largest set)`, strengthened by
   a greedy packing of pairwise-conflicting elements (no single set covers
   two of them, so each needs its own set). The upper bound is the better
   of two greedy covers.
4. **Prove.** A boolean IDA* decision search asks "cover within k?" for
   k from the lower bound upward: branch on the sets covering the lowest
   uncovered element, keep only non-dominated gains that can still fit,
   prune with the packing bound, take forced sets for degree-1 elements,
   and finish the last two/three levels with specialised tests instead of
   generic recursion.

## Why this shape

The expensive part of exact set cover is proving that no cover of size
`k` exists, so the code spends its effort there: the packing bound kills
hopeless branches before they fan out, gain dominance keeps sibling
branches from re-proving the same coverage, and the specialised
two/three-set finishers avoid recursive call overhead exactly where the
search tree is widest. Parsing is a single integer sweep over the whole
batch, and there are no imports beyond `os` and `sys`, so interpreter
start-up stays lean — it counts toward the timed run.

## License

MIT — see [LICENSE](LICENSE).
