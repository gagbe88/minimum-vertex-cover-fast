"""Exact minimum vertex cover sizes for a batch of small undirected graphs.

Reads the batch at /input/<id>.in and writes one integer per graph to /output/<id>.out. A graph
is split into connected parts and each part is solved on its own: isolated vertices are taken,
every leaf is taken at once along with the exclusion of its neighbour, degree two vertices are
contracted into their two neighbours, and the kernel
that is left is searched with a branch and bound over maximum independent sets, pruned by a
greedy colouring bound. The cover of a graph is its vertices outside a maximum independent set,
so the answer is the vertex count minus the independent set size.
"""

import os
import sys

NEIGHBOURS = ()


def independent_set_size(vertices):
    """Largest independent set inside one connected part, given as a bitmask of vertices."""
    return _expand(vertices, 0, _greedy_lower_bound(vertices))


def _greedy_lower_bound(vertices):
    """A quick independent set, to give the search a bound worth pruning against."""
    size = 0
    pool = vertices
    while pool:
        bit = pool & -pool
        size += 1
        pool &= ~NEIGHBOURS[bit.bit_length() - 1] & ~bit
    return size


def _expand(pool, chosen, best):
    """Branch and bound over the independent sets of pool, best is the size to beat.

    The bound is a greedy cover of the pool by cliques: an independent set takes at most one
    vertex from each clique, so the number of cliques bounds what is still reachable.
    """
    order = []
    bounds = []
    color = 0
    uncoloured = pool
    while uncoloured:
        color += 1
        avail = uncoloured
        while avail:
            bit = avail & -avail
            vertex = bit.bit_length() - 1
            order.append(vertex)
            bounds.append(color)
            uncoloured ^= bit
            avail ^= bit
            avail &= NEIGHBOURS[vertex]
    for i in range(len(order) - 1, -1, -1):
        if chosen + bounds[i] <= best:
            break
        vertex = order[i]
        bit = 1 << vertex
        if pool & bit:
            rest = pool & ~NEIGHBOURS[vertex] & ~bit
            if rest:
                found = _expand(rest, chosen + 1, best)
                if found > best:
                    best = found
            elif chosen + 1 > best:
                best = chosen + 1
            pool &= ~bit
    return best


def reduce_part(part):
    """Fold away isolated vertices and leaves, contract degree two vertices.

    Returns (independent set size already settled, bitmask of the kernel left over).
    """
    settled = 0
    while part:
        # Isolated vertex: it belongs to every maximum independent set.
        isolated = 0
        leaves = 0
        walk = part
        while walk:
            bit = walk & -walk
            walk ^= bit
            vertex = bit.bit_length() - 1
            around = NEIGHBOURS[vertex] & part
            if not around:
                isolated |= bit
            elif around & (around - 1) == 0:
                leaves |= bit
        if isolated:
            settled += isolated.bit_count()
            part &= ~isolated
            continue
        if leaves:
            # A leaf always belongs to some maximum independent set, so every leaf can be taken
            # at once, along with the exclusion of its one neighbour. The only exception is a
            # K2 component, whose two leaves may not both be taken: peel one of those first.
            twin = 0
            walk = leaves
            while walk:
                bit = walk & -walk
                walk ^= bit
                if NEIGHBOURS[bit.bit_length() - 1] & leaves:
                    twin |= bit
            if twin:
                bit = twin & -twin
                settled += 1
                part &= ~(bit | (NEIGHBOURS[bit.bit_length() - 1] & part))
                continue
            blocked = 0
            walk = leaves
            while walk:
                bit = walk & -walk
                walk ^= bit
                blocked |= NEIGHBOURS[bit.bit_length() - 1]
            settled += leaves.bit_count()
            part &= ~(leaves | blocked)
            continue
        folded = False
        walk = part
        while walk:
            bit = walk & -walk
            walk ^= bit
            vertex = bit.bit_length() - 1
            around = NEIGHBOURS[vertex] & part
            if around.bit_count() != 2:
                continue
            low = around & -around
            high = around ^ low
            first = low.bit_length() - 1
            second = high.bit_length() - 1
            if NEIGHBOURS[first] & high:
                continue
            # The path first, vertex, second contracts to one vertex, and one is added to the
            # independent set: the two ends never both enter it, and one of them always can.
            keep = low
            drop = bit | high
            merged = (NEIGHBOURS[first] | NEIGHBOURS[second]) & ~drop
            NEIGHBOURS[first] = merged
            for other in range(len(NEIGHBOURS)):
                if other == first or (merged >> other) & 1 == 0:
                    continue
                NEIGHBOURS[other] = (NEIGHBOURS[other] & ~drop) | keep
            settled += 1
            part &= ~drop
            folded = True
            break
        if not folded:
            break
    return settled, part


def cover_size(n, adjacency):
    """Minimum vertex cover size of one graph, given adjacency bitmasks."""
    global NEIGHBOURS
    NEIGHBOURS = adjacency
    unseen = (1 << n) - 1
    inside = 0
    while unseen:
        # Grow one connected part out of a single vertex.
        part = 0
        frontier = unseen & -unseen
        while frontier:
            part |= frontier
            reach = 0
            walk = frontier
            while walk:
                bit = walk & -walk
                walk ^= bit
                reach |= adjacency[bit.bit_length() - 1]
            frontier = reach & ~part
        unseen &= ~part
        settled, kernel = reduce_part(part)
        inside += settled
        if kernel:
            inside += independent_set_size(kernel)
    return n - inside


def solve_batch(text):
    """Answers for a whole batch, in the input's order."""
    tokens = text.split()
    at = 0
    total = int(tokens[at])
    at += 1
    answers = []
    for _ in range(total):
        n = int(tokens[at])
        m = int(tokens[at + 1])
        at += 2
        adjacency = [0] * n
        for _ in range(m):
            u = int(tokens[at])
            v = int(tokens[at + 1])
            at += 2
            if u == v:
                continue
            adjacency[u] |= 1 << v
            adjacency[v] |= 1 << u
        answers.append(cover_size(n, adjacency))
    return answers


def paths(argv):
    """Input and output paths: the batch in /input when graded, argv for local runs."""
    if len(argv) >= 2:
        source = argv[1]
        target = argv[2] if len(argv) >= 3 else os.path.join("output", os.path.basename(source))
        return source, target
    folder = "/input"
    names = sorted(name for name in os.listdir(folder) if name.endswith(".in"))
    if not names:
        names = sorted(os.listdir(folder))
    source = os.path.join(folder, names[0])
    stem = os.path.basename(source).rsplit(".", 1)[0]
    return source, os.path.join("/output", stem + ".out")


def main():
    source, target = paths(sys.argv)
    with open(source, "rb") as handle:
        text = handle.read().decode("ascii", "replace")
    answers = solve_batch(text)
    folder = os.path.dirname(target)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(target, "w", encoding="ascii", newline="\n") as handle:
        handle.write("".join("%d\n" % answer for answer in answers))


if __name__ == "__main__":
    main()
