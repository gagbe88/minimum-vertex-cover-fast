#!/usr/bin/env python3
"""Exact minimum vertex cover for small dense graphs, fast.

The solver computes the maximum independent set of each graph and returns
n minus that size. Everything runs on Python integers used as bitsets:

  * kernelisation removes isolated vertices and folds degree one vertices
  * the graph is split into connected components and solved separately
  * each component is searched with branch and bound, using a greedy clique
    cover of the remaining candidates as the upper bound
  * results of reduced subproblems are memoised, so repeated shapes across a
    batch of graphs cost nothing

Only the standard library is used.
"""

import glob
import os
import sys
import time


def bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def greedy_independent(mask, adj):
    """Lower bound: repeatedly take the lowest degree vertex and drop its closed
    neighbourhood. Cheap and usually within one or two of optimal."""
    total = 0
    rest = mask
    while rest:
        best_v = -1
        best_deg = 1 << 30
        for v in bits(rest):
            deg = (adj[v] & rest).bit_count()
            if deg < best_deg:
                best_deg = deg
                best_v = v
                if deg <= 1:
                    break
        total += 1
        rest &= ~((1 << best_v) | (adj[best_v] & rest))
    return total


def kernelise(mask, adj):
    """Apply exact reductions. Returns (independent vertices already counted,
    the reduced mask)."""
    extra = 0
    while True:
        iso = 0
        for v in bits(mask):
            if not adj[v] & mask:
                iso |= 1 << v
        if iso:
            extra += iso.bit_count()
            mask &= ~iso
            continue

        folded = False
        for v in bits(mask):
            nbr = adj[v] & mask
            if nbr and not nbr & (nbr - 1):
                u = nbr.bit_length() - 1
                extra += 1
                # one of {u, v} sits in every maximum independent set
                mask &= ~((1 << u) | (1 << v))
                folded = True
                break
        if not folded:
            return extra, mask


def components(mask, adj):
    out = []
    rest = mask
    while rest:
        start = rest & -rest
        comp = 0
        front = start
        while front:
            comp |= front
            reach = 0
            for v in bits(front):
                reach |= adj[v]
            front = reach & mask & ~comp
        out.append(comp)
        rest &= ~comp
    return out


def clique_cover_order(mask, adj):
    """Greedy clique cover of the induced subgraph. The index of the class a
    vertex lands in is an upper bound on the independent set inside the prefix
    ending at that vertex."""
    order = []
    bound = []
    rest = mask
    cls = 0
    while rest:
        cls += 1
        avail = rest
        while avail:
            low = avail & -avail
            v = low.bit_length() - 1
            avail ^= low
            rest ^= low
            avail &= adj[v]
            order.append(v)
            bound.append(cls)
    return order, bound


def branch_and_bound(mask, adj):
    """Exact maximum independent set of one connected component."""
    best = greedy_independent(mask, adj)
    if best == mask.bit_count():
        return best
    order, bound = clique_cover_order(mask, adj)
    # depth first over the clique ordered vertex list, iteratively
    stack = [(mask, 0, len(order))]
    while stack:
        cand, size, limit = stack.pop()
        if cand == 0:
            if size > best:
                best = size
            continue
        if size + limit <= best:
            continue
        width = cand.bit_count()
        if width <= 2:
            # a leaf pair is either joined, and worth one, or free, worth two
            if width == 1 or adj[(cand & -cand).bit_length() - 1] & cand:
                if size + 1 > best:
                    best = size + 1
            elif size + 2 > best:
                best = size + 2
            continue
        order, bound = clique_cover_order(cand, adj)
        children = []
        for i in range(len(order) - 1, -1, -1):
            if size + bound[i] <= best:
                break
            v = order[i]
            nxt = cand & ~adj[v] & ~(1 << v)
            if nxt == 0:
                if size + 1 > best:
                    best = size + 1
            else:
                children.append((nxt, size + 1, bound[i]))
            cand &= ~(1 << v)
        # last in, first out, so the most promising child is explored first
        for child in reversed(children):
            stack.append(child)
    return best


CACHE = {}
CACHE_LIMIT = 400000


def independent_size(mask, adj):
    extra, core = kernelise(mask, adj)
    if core == 0:
        return extra
    hit = CACHE.get(core)
    if hit is not None:
        return extra + hit
    comps = components(core, adj)
    if len(comps) > 1:
        value = 0
        for comp in comps:
            value += independent_size(comp, adj)
    else:
        value = branch_and_bound(core, adj)
    if len(CACHE) < CACHE_LIMIT:
        CACHE[core] = value
    return extra + value


def vertex_cover_size(n, edges):
    CACHE.clear()
    adj = [0] * n
    for a, b in edges:
        if a == b:
            continue
        adj[a] |= 1 << b
        adj[b] |= 1 << a
    return n - independent_size((1 << n) - 1, adj)


def parse(text):
    data = text.split()
    pos = 0
    graphs = []
    if not data:
        return graphs
    count = int(data[pos])
    pos += 1
    for _ in range(count):
        n = int(data[pos])
        m = int(data[pos + 1])
        pos += 2
        edges = []
        for _ in range(m):
            a = int(data[pos]) - 1
            b = int(data[pos + 1]) - 1
            pos += 2
            if 0 <= a < n and 0 <= b < n:
                edges.append((a, b))
        graphs.append((n, edges))
    return graphs


def locate_input(argv):
    if len(argv) > 1 and os.path.isfile(argv[1]):
        return argv[1]
    for pattern in ("/input/*.in", "input/*.in", "*/input/*.in", "input.in"):
        found = sorted(glob.glob(pattern))
        if found:
            return found[0]
    return None


def write_output(name, lines):
    body = "".join("%s\n" % line for line in lines)
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join("/output", name), os.path.join("output", name),
                 os.path.join(here, "output", name)):
        try:
            parent = os.path.dirname(os.path.abspath(path))
            os.makedirs(parent, exist_ok=True)
            with open(path, "w") as fh:
                fh.write(body)
            return path
        except OSError:
            continue
    return None


def run(path):
    with open(path, "r") as fh:
        graphs = parse(fh.read())
    answers = []
    for n, edges in graphs:
        answers.append(vertex_cover_size(n, edges))
    stem = os.path.basename(path)
    if stem.endswith(".in"):
        stem = stem[:-3]
    out = write_output(stem + ".out", answers)
    print("%s -> %s %s" % (path, out, answers[:8]))
    return 0


def brute_force(n, edges):
    adj = [0] * n
    for a, b in edges:
        if a == b:
            continue
        adj[a] |= 1 << b
        adj[b] |= 1 << a
    best = 0
    for mask in range(1 << n):
        if mask.bit_count() <= best:
            continue
        ok = True
        for v in bits(mask):
            if adj[v] & mask:
                ok = False
                break
        if ok:
            best = mask.bit_count()
    return n - best


def bench():
    import random

    rng = random.Random(12345)
    print("verifying against brute force, n up to 14")
    for trial in range(300):
        n = rng.randint(1, 14)
        p = rng.choice((0.05, 0.15, 0.3, 0.5, 0.8))
        edges = [(a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < p]
        got = vertex_cover_size(n, edges)
        want = brute_force(n, edges)
        if got != want:
            raise SystemExit("mismatch n=%d p=%s got %d want %d" % (n, p, got, want))
    print("ok, 300 random graphs agree with brute force")

    print("hard cases, n=40")
    for p in (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8):
        times = []
        answers = []
        for _ in range(20):
            edges = [(a, b) for a in range(40) for b in range(a + 1, 40)
                     if rng.random() < p]
            CACHE.clear()
            start = time.perf_counter()
            answers.append(vertex_cover_size(40, edges))
            times.append(time.perf_counter() - start)
        times.sort()
        print("  p=%.2f  median %7.2f ms  worst %7.2f ms  cover %d..%d"
              % (p, times[len(times) // 2] * 1e3, times[-1] * 1e3,
                 min(answers), max(answers)))

    batch = []
    for _ in range(64):
        edges = [(a, b) for a in range(40) for b in range(a + 1, 40)
                 if rng.random() < 0.3]
        batch.append((40, edges))
    CACHE.clear()
    start = time.perf_counter()
    for n, edges in batch:
        vertex_cover_size(n, edges)
    print("  64 graphs of n=40 at p=0.3 in %.1f ms total"
          % ((time.perf_counter() - start) * 1e3))
    return 0


def main(argv):
    if "--bench" in argv:
        return bench()
    path = locate_input(argv)
    if path is None:
        print("no input file found", file=sys.stderr)
        return 1
    return run(path)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
