import sys


def find(parent, cell):
    while parent[cell] != cell:
        parent[cell] = parent[parent[cell]]
        cell = parent[cell]
    return cell


def main():
    input = sys.stdin.buffer.readline
    h, w, q = map(int, input().split())
    end = h * w
    left = list(range(end + 1))
    right = list(range(end + 1))
    up = list(range(end + 1))
    down = list(range(end + 1))

    # Each array skips destroyed walls in its direction. The last entry is a sentinel.
    def destroy(cell):
        row, col = divmod(cell, w)
        left[cell] = find(left, cell - 1) if col > 0 else end
        right[cell] = find(right, cell + 1) if col + 1 < w else end
        up[cell] = find(up, cell - w) if row > 0 else end
        down[cell] = find(down, cell + w) if row + 1 < h else end

    remaining = end
    for _ in range(q):
        r, c = map(int, input().split())
        cell = (r - 1) * w + c - 1
        if right[cell] == cell:
            destroy(cell)
            remaining -= 1
        else:
            for parent in (left, right, up, down):
                wall = find(parent, cell)
                if wall != end:
                    destroy(wall)
                    remaining -= 1

    print(remaining)


main()
