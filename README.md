# 64-Maze Blitz Solver

![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)
![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/karmilanerila/64-maze-blitz-v3/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/karmilanerila/64-maze-blitz-v3/reward.svg)

Fast exact shortest-path solver for batches of grid mazes, written for
the make.fun bounty
[64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/c/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?ref=h379tqrk).

## Approach

Hybrid search, chosen per maze by the shape of the reached set:

- Bit-parallel BFS: open cells are bits of one Python int (the newline
  after each row doubles as a wall column, so steps never wrap). One
  BFS layer is a few C-level big-int shifts/ors against the unseen
  mask. This wins while the frontier is wide: open grids, caves,
  rooms, random walls.
- Bidirectional cell BFS: in one-cell-wide corridor mazes (perfect,
  serpentine, spiral) the frontier is a few cells but the distance is
  thousands of layers. After 32 bit layers, a narrow reached set
  triggers a switch to a bidirectional BFS over a padded bytearray
  that always expands the smaller frontier, which also exhausts
  walled pockets and unreachable components quickly.

The search starts from the endpoint with the larger linear index,
unless the other endpoint looks walled into a pocket (many more walls
on the cross through it). The target is only tested on layers of the
Manhattan distance's parity.

## Protocol

Reads the single `/input/<id>.in` file (T mazes, each `R C` followed by
R rows of `.`, `#`, `S`, `E`) and writes one answer per line to
`/output/<id>.out`: the fewest 4-directional steps from `S` to `E`, or
`-1` when unreachable. Python 3 standard library only.

## License

MIT, see [LICENSE](LICENSE).

---

Built for [make.fun](https://make.fun?ref=h379tqrk)
