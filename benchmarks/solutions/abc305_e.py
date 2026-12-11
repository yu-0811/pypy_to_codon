import sys
from heapq import heapify, heappop, heappush


def main():
    input = sys.stdin.buffer.readline
    n, m, k = map(int, input().split())
    graph = [[] for _ in range(n + 1)]
    for _ in range(m):
        a, b = map(int, input().split())
        graph[a].append(b)
        graph[b].append(a)

    best = [-1] * (n + 1)
    heap = []
    for _ in range(k):
        p, health = map(int, input().split())
        best[p] = health
        heap.append((-health, p))

    heapify(heap)
    while heap:
        neg_health, u = heappop(heap)
        health = -neg_health
        if health == 0:
            break
        if health != best[u]:
            continue
        for v in graph[u]:
            if health - 1 > best[v]:
                best[v] = health - 1
                heappush(heap, (1 - health, v))

    guarded = [v for v in range(1, n + 1) if best[v] >= 0]
    print(len(guarded))
    print(*guarded)


main()
