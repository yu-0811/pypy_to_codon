import sys
from collections import deque


def main():
    input = sys.stdin.buffer.readline
    n, m = map(int, input().split())
    graph = [[] for _ in range(n + 1)]
    for _ in range(m):
        a, b = map(int, input().split())
        graph[a].append(b)
        graph[b].append(a)

    mod = 10**9 + 7
    dist = [-1] * (n + 1)
    count = [0] * (n + 1)
    dist[1] = 0
    count[1] = 1
    queue = deque([1])
    while queue:
        u = queue.popleft()
        next_dist = dist[u] + 1
        for v in graph[u]:
            if dist[v] == -1:
                dist[v] = next_dist
                queue.append(v)
            if dist[v] == next_dist:
                count[v] = (count[v] + count[u]) % mod

    print(count[n])


main()
