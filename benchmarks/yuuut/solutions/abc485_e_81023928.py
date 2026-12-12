# library: https://github.com/yu-0811/competitive-programming-library
import sys,math;sys.setrecursionlimit(10**9)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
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
#//////////////////////////
N,M = ms()
G = [[] for i in range(N+1)]
for i in range(M):
    u,v,c = ms()
    G[u].append((v,c))
dist = [inf]*(N+1)
V = [-1] * (N+1)
dist2 = [inf]*(N+1)
dist[1] = 0
dist2[1] = 0
V[1] = 0
que = deque([(1,0,-1)])
while que:
    v,cost,c = que.popleft()
    if dist2[v] < cost: continue
    for v2,c2 in G[v]:
        if c == c2: continue
        if dist[v2] > cost+1:
            dist2[v2] = dist[v2]
            dist[v2] = cost+1
            V[v2] = c2
            que.append((v2,cost+1,c2))
        elif V[v2] != c2 and dist2[v2] > cost+1:
            dist2[v2] = cost+1
            que.append((v2,cost+1,c2))
print(dist[N] if dist[N] != inf else -1)