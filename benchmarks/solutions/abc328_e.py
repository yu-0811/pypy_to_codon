import sys
from itertools import combinations


def main():
    input = sys.stdin.buffer.readline
    n, m, k = map(int, input().split())
    edges = []
    for _ in range(m):
        u, v, w = map(int, input().split())
        edges.append((u - 1, v - 1, w))

    answer = k
    for tree in combinations(edges, n - 1):
        parent = list(range(n))
        weight = 0
        for u, v, w in tree:
            while parent[u] != u:
                u = parent[u]
            while parent[v] != v:
                v = parent[v]
            if u == v:
                break
            parent[u] = v
            weight += w
        else:
            answer = min(answer, weight % k)
            if answer == 0:
                break

    print(answer)


main()
