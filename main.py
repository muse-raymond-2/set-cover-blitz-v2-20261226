#!/usr/bin/env python3
"""Exact set cover (minimum number of subsets), CPU-race solver.

Grader I/O: each case is a file <input_dir>/<id>.in and the answer must be
written to <output_dir>/<id>.out, where the directories come from the
MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR environment variables and fall back
to /input and /output.  A .in file may hold a whole batch (first integer T,
then T instances) or a single instance (U M ... with no T); both are tried,
batch first, and the parse must consume every integer exactly.  If there is
no input directory / no .in file but stdin carries data, stdin -> stdout is
used instead (local testing).

Instance format: 'U M' followed by M lines, each 'k' then k element indices
in 0..U-1.  Output: one line per instance, the minimum number of subsets
covering the universe, or -1 if impossible.
"""

import os
import sys

try:
    _popcount = int.bit_count
except AttributeError:  # very old Python fallback
    def _popcount(x):
        return bin(x).count("1")


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------

def _parse_one(ints, pos):
    """Parse one instance starting at pos; return (U, masks, new_pos) or None."""
    n = len(ints)
    if pos + 2 > n:
        return None
    u = ints[pos]
    m = ints[pos + 1]
    pos += 2
    if u < 0 or m < 0:
        return None
    masks = []
    for _ in range(m):
        if pos >= n:
            return None
        k = ints[pos]
        pos += 1
        if k < 0 or pos + k > n:
            return None
        mask = 0
        for j in range(pos, pos + k):
            e = ints[j]
            if e < 0 or e >= u:
                return None
            mask |= 1 << e
        pos += k
        masks.append(mask)
    return u, masks, pos


def parse_cases(ints):
    """Return a list of (U, masks).  Try batch format (leading T) first and
    require it to consume all integers; otherwise try a single instance."""
    if not ints:
        return []
    # Batch format: T followed by T instances, consuming everything.
    t = ints[0]
    if t >= 0:
        cases = []
        pos = 1
        ok = True
        for _ in range(t):
            parsed = _parse_one(ints, pos)
            if parsed is None:
                ok = False
                break
            u, masks, pos = parsed
            cases.append((u, masks))
        if ok and pos == len(ints):
            return cases
    # Single instance format.
    parsed = _parse_one(ints, 0)
    if parsed is not None and parsed[2] == len(ints):
        return [(parsed[0], parsed[1])]
    # Neither consumed everything exactly: fall back to whichever parses
    # (valid grader inputs should never land here).
    if parsed is not None:
        return [(parsed[0], parsed[1])]
    return []


# --------------------------------------------------------------------------
# Solver
# --------------------------------------------------------------------------

def _greedy(masks, full, first=-1):
    """Greedy cover; optionally force masks[first] as the first pick.
    Returns the number of sets used (full must be coverable)."""
    uncovered = full
    used = 0
    if first >= 0:
        uncovered &= ~masks[first]
        used = 1
    while uncovered:
        best_gain = 0
        best_mask = 0
        for mask in masks:
            gain = _popcount(mask & uncovered)
            if gain > best_gain:
                best_gain = gain
                best_mask = mask
        # coverable => best_gain >= 1
        uncovered &= ~best_mask
        used += 1
    return used


def solve_one(u, raw_masks):
    """Minimum number of subsets covering {0..u-1}, or -1 if impossible."""
    if u == 0:
        return 0
    full = (1 << u) - 1

    # Deduplicate, drop empty sets.
    masks = list({m for m in raw_masks if m})
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1
    if full in masks:
        return 1

    # Drop dominated sets: if A is a subset of B, A is never needed.
    masks.sort(key=_popcount, reverse=True)
    kept = []
    for m in masks:
        dominated = False
        for big in kept:
            if m & ~big == 0:
                dominated = True
                break
        if not dominated:
            kept.append(m)
    masks = kept

    # Element -> indices of sets covering it; co[e] = union of those sets
    # (elements that can share a set with e), for the packing lower bound.
    elem_sets = [[] for _ in range(u)]
    for i, m in enumerate(masks):
        mm = m
        while mm:
            lsb = mm & -mm
            elem_sets[lsb.bit_length() - 1].append(i)
            mm ^= lsb
    co = [0] for _ in range(u)
    for e in range(u):
        c = 0
        for i in elem_sets[e]:
            c |= masks[i]
        co[e] = c
    degree = [len(elem_sets[e]) for e in range(u)]
    # Elements in increasing degree order, for the packing bound scan.
    packing_order = sorted(range(u), key=lambda e: degree[e])
    max_set_size = max(_popcount(m) for m in masks)

    def lower_bound(uncovered, limit):
        """Lower bound on sets needed for `uncovered`, but may stop early
        once the bound exceeds `limit` (callers only compare against it):
        max(ceil(|uncovered| / max gain), packing bound)."""
        if not uncovered:
            return 0
        max_gain = 0
        for m in masks:
            g = _popcount(m & uncovered)
            if g > max_gain:
                max_gain = g
                if max_gain == max_set_size:
                    break
        lb = (_popcount(uncovered) + max_gain - 1) // max_gain
        if lb > limit:
            return lb
        # Packing: greedily pick uncovered elements (rarest first) no two
        # of which can be covered by one set; each needs its own set.
        remaining = uncovered
        packing = 0
        for e in packing_order:
            if remaining >> e & 1:
                packing += 1
                if packing > limit:
                    return packing
                remaining &= ~co[e]
                if not remaining:
                    break
        return lb if lb >= packing else packing

    # Upper bound: plain greedy plus greedy from every forced first pick.
    best = _greedy(masks, full)
    if best > 2:
        for i in range(len(masks)):
            cand = _greedy(masks, full, i)
            if cand < best:
                best = cand
                if best == 2:
                    break

    lb0 = lower_bound(full, best)
    if lb0 >= best:
        return best

    sys.setrecursionlimit(10000)
    failed = {}  # uncovered -> largest k already proven insufficient

    def can_cover(uncovered, k):
        """Can `uncovered` be covered with at most k sets?"""
        if not uncovered:
            return True
        if k <= 0:
            return False
        if failed.get(uncovered, -1) >= k:
            return False
        if lower_bound(uncovered, k) > k:
            if failed.get(uncovered, -1) < k:
                failed[uncovered] = k
            return False

        # Branch on the uncovered element with the fewest covering sets.
        chosen = -1
        chosen_deg = None
        r = uncovered
        while r:
            lsb = r & -r
            e = lsb.bit_length() - 1
            d = degree[e]
            if chosen_deg is None or d < chosen_deg:
                chosen_deg = d
                chosen = e
                if d == 1:
                    break
            r ^= lsb

        # Candidate gains, largest first, dominated gains dropped.
        gains = []
        for i in elem_sets[chosen]:
            gains.append(masks[i] & uncovered)
        gains.sort(key=_popcount, reverse=True)
        pruned = []
        for g in gains:
            dominated = False
            for big in pruned:
                if g & ~big == 0:
                    dominated = True
                    break
            if not dominated:
                pruned.append(g)

        # Gain filter: after taking a candidate, the remaining k-1 sets can
        # cover at most (k-1) * max_set_size new elements, so a candidate
        # whose gain is below this threshold can never lead to a k-cover.
        min_gain = _popcount(uncovered) - (k - 1) * max_set_size
        for g in pruned:
            if _popcount(g) < min_gain:
                break  # gains are in decreasing order
            if g == uncovered:
                return True
            if can_cover(uncovered & ~g, k - 1):
                return True
        if failed.get(uncovered, -1) < k:
            failed[uncovered] = k
        return False

    # Iterative deepening on the answer between the bounds.
    for k in range(lb0, best):
        if can_cover(full, k):
            return k
    return best


def solve_text(text):
    ints = list(map(int, text.split()))
    answers = [str(solve_one(u, masks)) for u, masks in parse_cases(ints)]
    return "".join(a + "\n" for a in answers)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"

    in_files = []
    if os.path.isdir(in_dir):
        in_files = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))

    if in_files:
        os.makedirs(out_dir, exist_ok=True)
        for name in in_files:
            with open(os.path.join(in_dir, name), "r") as fh:
                result = solve_text(fh.read())
            out_name = name.rsplit(".", 1)[0] + ".out"
            with open(os.path.join(out_dir, out_name), "w") as fh:
                fh.write(result)
        return

    # Fallback for local testing: stdin -> stdout.
    if not sys.stdin.isatty():
        data = sys.stdin.read()
        if data.strip():
            sys.stdout.write(solve_text(data))


if __name__ == "__main__":
    main()
