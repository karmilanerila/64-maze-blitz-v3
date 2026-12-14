"""64-Maze Blitz solver: hybrid bit-parallel / bidirectional BFS.

Each maze row is kept with its trailing newline as a wall column, so a
cell at linear index p has neighbours p-1, p+1, p-W, p+W (W = C+1) and
horizontal steps can never wrap into the next row.

Open cells become bits of one Python int (bit p = cell p).  A BFS layer
is then a handful of C-level big-int shifts/ors against the unseen
mask, which is very fast while the frontier is wide (open grids, caves,
rooms, random walls).  In one-cell-wide corridor mazes the frontier is
a few cells but the distance is thousands of layers, so after 32 layers
we measure how many cells were reached: a narrow reached set means a
corridor maze, and we switch to a bidirectional cell BFS that expands
the smaller frontier and handles pockets/unreachable ends quickly.

The search starts from the endpoint with the larger linear index (the
target bit is then small, so the per-layer target test is cheap),
unless the other endpoint looks walled into a pocket (many more walls
on the cross through it), in which case starting there dies fast when
the maze is unreachable.  The target can only be reached at layers of
the Manhattan distance's parity, so it is tested only on those layers.
"""

from os import chmod, environ, listdir

# '#' (35) and '\n' (10) map to 0, everything else ('.', 'S', 'E') to 1.
TAB01 = b"1" * 10 + b"0" + b"1" * 24 + b"0" + b"1" * 220
TABBYTE = b"\x01" * 10 + b"\x00" + b"\x01" * 24 + b"\x00" + b"\x01" * 220


def cell_bidir(rows, cols, seg):
    """Bidirectional BFS over a padded bytearray grid.

    Marks: 0 wall/padding, 1 open, 2 reached from S, 3 reached from E.
    Expanding the smaller frontier keeps pocket and dense-unreachable
    mazes cheap: the small side exhausts itself first.
    """
    width = cols + 1
    grid = bytearray(width)
    grid += seg.translate(TABBYTE)
    grid += bytes(width)
    start = seg.find(83) + width
    goal = seg.find(69) + width
    grid[start] = 2
    grid[goal] = 3
    front_a = [start]
    front_b = [goal]
    dist_a = 0
    dist_b = 0
    while front_a and front_b:
        if len(front_a) <= len(front_b):
            dist_a += 1
            nxt = []
            append = nxt.append
            for pos in front_a:
                nb = pos - 1
                val = grid[nb]
                if val == 1:
                    grid[nb] = 2
                    append(nb)
                elif val == 3:
                    return dist_a + dist_b
                nb = pos + 1
                val = grid[nb]
                if val == 1:
                    grid[nb] = 2
                    append(nb)
                elif val == 3:
                    return dist_a + dist_b
                nb = pos - width
                val = grid[nb]
                if val == 1:
                    grid[nb] = 2
                    append(nb)
                elif val == 3:
                    return dist_a + dist_b
                nb = pos + width
                val = grid[nb]
                if val == 1:
                    grid[nb] = 2
                    append(nb)
                elif val == 3:
                    return dist_a + dist_b
            front_a = nxt
        else:
            dist_b += 1
            nxt = []
            append = nxt.append
            for pos in front_b:
                nb = pos - 1
                val = grid[nb]
                if val == 1:
                    grid[nb] = 3
                    append(nb)
                elif val == 2:
                    return dist_a + dist_b
                nb = pos + 1
                val = grid[nb]
                if val == 1:
                    grid[nb] = 3
                    append(nb)
                elif val == 2:
                    return dist_a + dist_b
                nb = pos - width
                val = grid[nb]
                if val == 1:
                    grid[nb] = 3
                    append(nb)
                elif val == 2:
                    return dist_a + dist_b
                nb = pos + width
                val = grid[nb]
                if val == 1:
                    grid[nb] = 3
                    append(nb)
                elif val == 2:
                    return dist_a + dist_b
            front_b = nxt
    return -1


def cross_walls(seg, rows, cols, width, row, col):
    """Walls on the radius-8 cross through (row, col)."""
    lo = col - 8
    if lo < 0:
        lo = 0
    hi = col + 9
    if hi > cols:
        hi = cols
    total = seg[row * width + lo:row * width + hi].count(35)
    top = row - 8
    if top < 0:
        top = 0
    bottom = row + 9
    if bottom > rows:
        bottom = rows
    total += seg[top * width + col:bottom * width + col:width].count(35)
    return total


def solve_one(rows, cols, seg):
    width = cols + 1
    unseen = int(seg.translate(TAB01)[::-1], 2)
    open_mask = unseen
    start = seg.find(83)
    goal = seg.find(69)
    s_row, s_col = divmod(start, width)
    g_row, g_col = divmod(goal, width)
    manhattan = abs(s_row - g_row) + abs(s_col - g_col)
    if start < goal:
        start, goal = goal, start
        s_row, s_col, g_row, g_col = g_row, g_col, s_row, s_col
    if rows * cols >= 4000:
        # A goal walled into a pocket is the cheaper end to start from:
        # its component exhausts in a few layers if unreachable.
        if cross_walls(seg, rows, cols, width, g_row, g_col) - \
                cross_walls(seg, rows, cols, width, s_row, s_col) >= 4:
            start, goal = goal, start
    frontier = 1 << start
    unseen ^= frontier
    target = 1 << goal
    dist = 0
    # First layer that can hold the target; then every second layer.
    target_layer = manhattan
    check_at = 32 if rows * cols >= 4000 else -1
    while frontier:
        dist += 1
        frontier = ((frontier << 1) | (frontier >> 1) |
                    (frontier << width) | (frontier >> width)) & unseen
        if dist == target_layer:
            if frontier & target:
                return dist
            target_layer += 2
        unseen ^= frontier
        if dist == check_at:
            open_count = open_mask.bit_count()
            reached = open_count - unseen.bit_count()
            if reached < 160 and reached * 2 < open_count:
                # Narrow reached set after 32 layers: corridor maze,
                # where cell BFS beats thousands of bit layers.
                return cell_bidir(rows, cols, seg)
    return -1


def solve(data):
    pos = data.find(b"\n") + 1
    count = int(data[:pos - 1])
    answers = []
    append = answers.append
    for _ in range(count):
        nl = data.find(b"\n", pos)
        sp = data.find(b" ", pos)
        rows = int(data[pos:sp])
        cols = int(data[sp + 1:nl])
        begin = nl + 1
        end = begin + rows * (cols + 1)
        append(str(solve_one(rows, cols, data[begin:end])))
        pos = end
    return "\n".join(answers) + "\n"


def main():
    try:
        names = [name for name in listdir("/input") if name.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as handle:
            data = handle.read()
        out_dir = environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
        out_path = out_dir + "/" + name[:-3] + ".out"
        with open(out_path, "wb") as handle:
            handle.write(solve(data).encode())
        chmod(out_path, 0o644)
    else:
        # Local sample check only; grading always mounts /input.
        from sys import stdin, stdout
        stdout.write(solve(stdin.buffer.read()))


if __name__ == "__main__":
    main()
