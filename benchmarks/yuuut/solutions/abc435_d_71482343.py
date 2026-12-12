# oj t -c "python3 main.py"
import sys,math
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
#from more_itertools import distinct_permutations,distinct_combinations
#from sortedcontainers import SortedList,SortedSet
def input():return sys.stdin.readline().rstrip()
def ii(): return int(input())
def ms(): return map(int, input().split())
def li(): return list(map(int,input().split()))
inf = pow(10,18)
mod = 998244353
#/////////////////////////////////
N,M =ms()
G = [set() for _ in range(N+1)]
for _ in range(M):
  u,v = ms()
  G[v].add(u)
vis = [False] * (N+1)
def bfs(v):
    global vis
    vis[v] = True
    que = deque()
    que.append(v)
    while que:
        v = que.popleft()
        d = []
        for v2 in G[v]:
            if vis[v2]: continue
            vis[v2] = True
            que.append(v2)
            d.append(v2)
        for dd in d: G[v].discard(dd)
Q = ii()
for _ in range(Q):
    f,v = ms()
    if f == 1:
        bfs(v)
    else:
        print("Yes" if vis[v] else "No")