# oj t -c "python3 main.py"
import sys,math;sys.setrecursionlimit(10**9)
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
#from more_itertools import distinct_permutations,distinct_combinations
def input():return sys.stdin.readline().rstrip()
def ii(): return int(input())
def ms(): return map(int, input().split())
def li(): return list(map(int,input().split()))
inf = pow(10,18)
mod = 998244353
#/////////////////////////////////
N,M,L,S,T = ms()
G = [[] for _ in range(N+1)]
for _ in range(M):
  u,v,w = ms()
  G[u].append((v,w))
ans = []
que = deque([(1,0,0)])
while que:
    v,l,w = que.popleft()
    if l == L:
        if S <= w <= T:
            ans.append(v)
        continue
    for v2,w2 in G[v]:
        if w+w2 > T:
            continue
        que.append((v2,l+1,w+w2))
ans = list(set(ans))
ans.sort()
print(*ans)