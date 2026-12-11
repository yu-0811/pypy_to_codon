import sys
from collections import deque


def main():
    input = sys.stdin.buffer.readline
    n, m = map(int, input().split())
    graph = [[] for _ in range(n + 1)]
    indegree = [0] * (n + 1)
    for _ in range(m):
        x, y = map(int, input().split())
        graph[x].append(y)
        indegree[y] += 1

    queue = deque(v for v in range(1, n + 1) if indegree[v] == 0)
    dist = [0] * (n + 1)
    while queue:
        u = queue.popleft()
        for v in graph[u]:
            dist[v] = max(dist[v], dist[u] + 1)
            indegree[v] -= 1
            if indegree[v] == 0:
                queue.append(v)

    print(max(dist))


main()
