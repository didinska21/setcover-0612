"""Exact minimum set cover — fast IDA* over bitmasks (Python stdlib only).

For every instance the answer is the smallest number of given subsets whose
union is the whole universe {0..U-1}, or -1 when some element is uncoverable.

Method, per instance:
  * Dedupe subsets, drop dominated ones (a subset of another kept set can
    never help an optimum), and relabel elements rarest-first so the
    lowest uncovered bit is always a hard, low-degree element to branch on.
  * Lower bound: ceil(U / largest set), strengthened by a greedy packing
    of pairwise-conflicting elements (no single set covers two of them).
  * Upper bound: two greedy covers (global best-gain, and best-gain among
    sets covering the lowest uncovered element).
  * Decision search "cover within k?" for k = lower bound, lower bound+1,
    ... up to the greedy bound. The search is boolean IDA*: branch on the
    sets covering the lowest uncovered element, keep only non-dominated
    gains large enough to still fit, prune with the packing bound, and
    finish the last levels with specialised can2/can3 tests instead of
    generic recursion. A degree-1 element forces its only set.

I/O contract: the grader mounts one batch file in the input directory
(MAKEFUN_INPUT_DIR, default /input) and expects the answers in the output
directory (MAKEFUN_OUTPUT_DIR, default /output) under the same stem with a
.out suffix. With no input file present, the batch is read from stdin and
answers go to stdout, which keeps local sample checks working.
"""
import os
import sys

sys.setrecursionlimit(10000)


def solve_instance(U, masks):
    """Exact minimum cover size for universe size U and subset bitmasks."""
    if U == 0:
        return 0
    full = (1 << U) - 1

    # Dedupe, drop empty sets, and bail out early if uncoverable.
    seen = set()
    sets = []
    for m in masks:
        m &= full
        if m and m not in seen:
            seen.add(m)
            sets.append(m)
    union = 0
    for m in sets:
        union |= m
    if union != full:
        return -1

    # Largest first; then dominance removal is a single forward pass.
    sets.sort(key=int.bit_count, reverse=True)
    maxsize = sets[0].bit_count()
    if sets[-1].bit_count() != maxsize:
        kept = []
        for m in sets:
            for k in kept:
                if m & ~k == 0:
                    break
            else:
                kept.append(m)
        sets = kept

    # Relabel elements rarest-first: bit 0 becomes the scarcest element.
    degree0 = [0] * U
    for m in sets:
        mm = m
        while mm:
            b = mm & -mm
            degree0[b.bit_length() - 1] += 1
            mm ^= b
    perm = sorted(range(U), key=lambda e: degree0[e])
    inv = [0] * U
    for i, e in enumerate(perm):
        inv[e] = i
    relabelled = []
    for m in sets:
        nm = 0
        mm = m
        while mm:
            b = mm & -mm
            nm |= 1 << inv[b.bit_length() - 1]
            mm ^= b
        relabelled.append(nm)
    sets = relabelled
    degree = [degree0[perm[i]] for i in range(U)]

    # Per-element set lists, and each element's conflict mask (every element
    # sharing a set with it) for the packing bound.
    elem_sets = [[] for _ in range(U)]
    for m in sets:
        mm = m
        while mm:
            b = mm & -mm
            elem_sets[b.bit_length() - 1].append(m)
            mm ^= b
    conflict = [0] * U
    for e in range(U):
        c = 0
        for m in elem_sets[e]:
            c |= m
        conflict[e] = c
    # Packing order: least-conflicting elements first packs tighter.
    pack_items = [(1 << e, conflict[e]) for e in
                  sorted(range(U), key=lambda e: conflict[e].bit_count())]

    def packing_lb(uncovered, rem, pack_items=pack_items):
        """Greedy packing bound; stops as soon as it exceeds rem."""
        blocked = 0
        cnt = 0
        for bit, conf in pack_items:
            if uncovered & bit and not blocked & bit:
                cnt += 1
                if cnt > rem:
                    return cnt
                blocked |= conf
        return cnt

    def packing_idx(uncovered, rem, conflict=conflict):
        """Cheaper index-order packing for the shallow can2/can3 levels."""
        cnt = 0
        u = uncovered
        while u:
            e = (u & -u).bit_length() - 1
            cnt += 1
            if cnt > rem:
                return cnt
            u &= ~conflict[e]
        return cnt

    lb = -(-U // maxsize)
    pack_root = packing_lb(full, 10 ** 9)
    use_packing = pack_root > lb
    if use_packing:
        lb = pack_root

    def greedy(mode):
        uncovered = full
        cnt = 0
        while uncovered:
            if mode == 2:
                cand = elem_sets[(uncovered & -uncovered).bit_length() - 1]
            else:
                cand = sets
            best_m = 0
            best_key = -1
            for m in cand:
                g = (m & uncovered).bit_count()
                if g > best_key:
                    best_key = g
                    best_m = m
            uncovered &= ~best_m
            cnt += 1
        return cnt

    ub = greedy(0)
    g2 = greedy(2)
    if g2 < ub:
        ub = g2
    if lb >= ub:
        return ub

    def can2(u, elem_sets=elem_sets, maxsize=maxsize):
        """Can the uncovered mask u be covered by at most 2 sets?"""
        pc = u.bit_count()
        if pc > 2 * maxsize:
            return False
        if use_packing and packing_idx(u, 2) > 2:
            return False
        e = (u & -u).bit_length() - 1
        min_gain = pc - maxsize
        kept = []
        for m in elem_sets[e]:
            if u & ~m == 0:
                return True
            g = m & u
            if g.bit_count() < min_gain:
                continue
            for k in kept:
                if g & ~k == 0:
                    break
            else:
                kept.append(g)
                r = u & ~g
                e2 = (r & -r).bit_length() - 1
                for m2 in elem_sets[e2]:
                    if r & ~m2 == 0:
                        return True
        return False

    def can3(u, elem_sets=elem_sets, maxsize=maxsize):
        """Can the uncovered mask u be covered by at most 3 sets?"""
        pc = u.bit_count()
        if pc > 3 * maxsize:
            return False
        if use_packing and packing_idx(u, 3) > 3:
            return False
        e = (u & -u).bit_length() - 1
        min_gain = pc - 2 * maxsize
        kept = []
        for m in elem_sets[e]:
            g = m & u
            if g.bit_count() < min_gain:
                continue
            for k in kept:
                if g & ~k == 0:
                    break
            else:
                kept.append(g)
                r = u & ~g
                if not r or can2(r):
                    return True
        return False

    def dfs(uncovered, rem, elem_sets=elem_sets, degree=degree,
            maxsize=maxsize):
        """Can uncovered be covered within rem more sets? (rem >= 4)"""
        pc = uncovered.bit_count()
        if pc > rem * maxsize:
            return False
        e = (uncovered & -uncovered).bit_length() - 1
        if degree[e] == 1:
            # Only one set covers e: taking it is forced.
            r = uncovered & ~elem_sets[e][0]
            return can3(r) if rem == 4 else dfs(r, rem - 1)
        if use_packing and packing_lb(uncovered, rem) > rem:
            return False
        # A gain smaller than this leaves too much for rem-1 sets.
        min_gain = pc - (rem - 1) * maxsize
        gains = [m & uncovered for m in elem_sets[e]]
        gains.sort(key=int.bit_count, reverse=True)
        kept = []
        for g in gains:
            if g.bit_count() < min_gain:
                break
            for k in kept:
                if g & ~k == 0:
                    break
            else:
                kept.append(g)
        if rem == 4:
            for g in kept:
                if can3(uncovered & ~g):
                    return True
        else:
            for g in kept:
                if dfs(uncovered & ~g, rem - 1):
                    return True
        return False

    k = lb
    while k < ub:
        if k == 1:
            e = (full & -full).bit_length() - 1
            ok = any(full & ~m == 0 for m in elem_sets[e])
        elif k == 2:
            ok = can2(full)
        elif k == 3:
            ok = can3(full)
        else:
            ok = dfs(full, k)
        if ok:
            return k
        k += 1
    return ub


def solve_data(data):
    """Parse one batch (T instances) and return the answer lines as bytes."""
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    t = nums[0]
    idx = 1
    out = []
    for _ in range(t):
        U = nums[idx]
        M = nums[idx + 1]
        idx += 2
        masks = []
        for _ in range(M):
            k = nums[idx]
            idx += 1
            m = 0
            for j in range(idx, idx + k):
                m |= 1 << nums[j]
            idx += k
            masks.append(m)
        out.append(str(solve_instance(U, masks)))
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        result = solve_data(data)
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError:
            pass
        with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
            f.write(result)
    else:
        data = sys.stdin.buffer.read()
        if data:
            sys.stdout.buffer.write(solve_data(data))


if __name__ == "__main__":
    main()
