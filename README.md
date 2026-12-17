# Minimum Vertex Cover: Fast Exact Graph Kernel

An entry for the make.fun contest u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd. The program reads a batch of small undirected graphs and writes the exact size of a minimum vertex cover for each, in Python 3.13 with the standard library only. Each graph is held as one integer bitmask per vertex and split into connected parts, and each part is reduced before any search: isolated vertices are taken, every leaf is taken at once along with the exclusion of its one neighbour, and a degree two vertex whose two neighbours are not joined is contracted into a single vertex. The kernel that survives goes to a branch and bound over maximum independent sets, where the bound is a greedy cover of the remaining vertices by cliques, since an independent set takes at most one vertex from each clique. The answer is the vertex count minus the independent set size.

[![make.fun contest](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![contest rank](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/gagbe88/minimum-vertex-cover-fast/rank.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)
[![contest reward](https://make.fun/badge/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd/gagbe88/minimum-vertex-cover-fast/reward.svg)](https://make.fun/bounty/u-bryanphan-minimum-vertex-cover-fast-exact-graph-b785c0fd)

The entry point is main.py. It reads the batch from the only file in /input, takes the id from that
file name and writes /output/<id>.out, one integer per line. For local runs it also accepts an input
path and an output path as arguments.

Checked against the kit's three public examples, which match the reference answers line for line,
against brute force on 160 small random graphs with repeated edges and self loops mixed in, against
Konig's theorem on bipartite graphs and grids, against a leaf count on trees, and against the fixed
answers of complete graphs, cycles, complete multipartite graphs, the 4 and 5 dimensional cubes, a
prism, the Petersen graph, the Kneser graphs K(7,2) and K(8,2) and the Grotzsch graph. The leaf rule used to be applied one leaf at a time with a full rescan after each one; batching
it cut a caterpillar batch from 5.0 to 1.8 milliseconds and a path batch from 8.8 to 6.5, with
the 543 case brute force check of forests, stars and perfect matchings still exact. Batches of 64
graphs of 40 vertices ran in 0.03 to 0.12 seconds of wall time including the interpreter start,
against a cap of 1.9 seconds.
