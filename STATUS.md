# STATUS — 64-maze-blitz V3 (FASE1035, 14 Dec 2026)

Gap attacked: CPU time. Live board (coordinator): V2 rank 18,
cpu_us 8900, score 100, 3/3; rank 10 at 6800. Top 1-3 at cpu 0 are
treated as coarse-timer artifacts, not a target.

## Design

Hybrid per maze: bit-parallel BFS layers over an int mask (newline =
wall column) while the frontier is wide; after 32 layers, a narrow
reached set (<160 cells and <half of open cells, maze >= 4000 cells)
switches to bidirectional cell BFS expanding the smaller frontier.
Start endpoint: larger linear index, unless the other endpoint has
>=4 more walls on its radius-8 cross (pocket start). Target tested
only on Manhattan-parity layers.

## Local scores per dimension

Correctness (independent plain-BFS reference in a separate harness):
- Kit examples ex1-brief, ex2-edges, p1-practice: exact match.
- Synthetic suite (open, cave, random, dense, perfect, braided,
  serpentine, spiral, rooms, pocket, 2x120/120x2 corridor, small):
  0 mismatches.
- 600 random fuzz mazes (2-40, wall density 0-0.55, random S/E):
  0 mismatches. 29 larger mazes (perfect/braided/open up to 119x119,
  serpentine/spiral/pocket/rooms): 0 mismatches.
- Edge cases: 2x2 adjacent, 2x2 diagonal-only (-1), 2x120 and 120x2
  corridors, sample from the brief (8, -1): all exact.
- Determinism: practice input solved twice, byte-identical.

Timing (local, Python 3.12, median; grader is Python 3.13 on slower
hardware, so only ratios matter). Hybrid vs pure bit-parallel
candidate measured interleaved in the same session:

| Case | Pure bit | Hybrid V3 |
|---|---|---|
| practice (40 mazes, 212k cells) | 7.22 ms | 7.38 ms |
| perfect 119x119 x4 | 20.52 ms | 6.36 ms |
| serpentine x3 | 25.40 ms | 7.77 ms |
| pocket-unreachable 100x100 x20 | 5.36 ms | 0.86 ms |
| open 120x120 x4 | 3.37 ms | 3.19 ms |
| braided 119x119 x4 | 4.68 ms | 4.30 ms |

Practice end-to-end solve() after the countdown revision:
median 7.17 ms, min 7.05 ms.

The hybrid pays ~2% on the mixed practice set to gain 3.2x on
perfect/serpentine/spiral corridor mazes and 6.3x on pocket mazes,
which are whole hidden tests (39 serpentine/spiral, 31 perfect/
braided, 26 pocket). No hardcoding or test memorization; the switch
is driven only by reached-set size.

## Risks

- A maze whose reached set is narrow at layer 32 but opens into a
  wide area afterwards would switch to cell BFS and lose the
  bit-parallel advantage; the <160-cell and <half-open thresholds
  plus the 4000-cell minimum bound that loss, and no synthetic or
  practice maze hit it.
- Pocket detection is a heuristic (cross wall count); it only picks
  the start endpoint, never affects correctness.
- Bidirectional meeting formula (dist_a + dist_b on first contact
  with the other mark) verified against the reference on all
  suites above, including unreachable and adjacent cases.
