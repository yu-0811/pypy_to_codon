from collections import deque


def main():
    rows, cols = map(int, input().split())
    sy, sx = map(int, input().split())
    gy, gx = map(int, input().split())
    maze = [input() for _ in range(rows)]
    sy -= 1
    sx -= 1
    gy -= 1
    gx -= 1

    dist = [[-1] * cols for _ in range(rows)]
    dist[sy][sx] = 0
    queue = deque([(sy, sx)])
    while queue:
        y, x = queue.popleft()
        if y == gy and x == gx:
            print(dist[y][x])
            return
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if maze[ny][nx] == "." and dist[ny][nx] == -1:
                dist[ny][nx] = dist[y][x] + 1
                queue.append((ny, nx))


main()
