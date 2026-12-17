# Minimum Vertex Cover, Exact and Fast

An exact minimum vertex cover solver for the make.fun contest `u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd`. Judged on exactness first, then on CPU time, so the code is a branch and bound search over the complement problem, maximum independent set, with every cheap reduction applied before the search starts.

[![make.fun contest](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![contest rank](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/gagbe88/minimum-vertex-cover-fast/rank.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![contest reward](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/gagbe88/minimum-vertex-cover-fast/reward.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)

## Usage

```
python3 main.py            # reads the single .in file under /input/
python3 main.py path.in    # explicit input, useful for testing
python3 main.py --bench    # self check against brute force plus timings
```

Output is written to `/output/<id>.out`, falling back to `output/<id>.out`. One integer per line, in input order.

## Method

Each graph is held as a list of bitmask neighbourhoods. The answer is `n` minus the maximum independent set size.

Reductions run first and repeat until nothing changes: isolated vertices always belong to a maximum independent set, and a vertex of degree one together with its neighbour always contribute exactly one vertex. After that the graph is cut into connected components, which are solved separately and summed, because independent sets never interact across components.

Each remaining component goes through branch and bound. Candidates are ordered by a greedy clique cover, and the index of a vertex in that cover bounds the independent set reachable from it, so whole branches die without being explored. A greedy independent set supplies the initial lower bound. Candidate sets of one or two vertices are answered outright rather than covered, and children are pushed in reverse so the most promising branch is explored first and the bound tightens early. Reduced subproblems are memoised inside a graph, so repeated shapes cost nothing.

`--bench` checks 300 random graphs against exhaustive search and times 20 graphs per density at n=40. On this machine the worst n=40 case is under 1.5 milliseconds, a batch of 64 such graphs finishes in about 27 milliseconds, and 200 graphs at p=0.2 take 106 milliseconds.
