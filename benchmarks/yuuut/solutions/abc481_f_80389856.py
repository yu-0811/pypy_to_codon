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
G = [[] for _ in range(N+1)]
for _ in range(M):
    a,b,c = ms()
    G[a].append((b,c))
dist = [inf]*(N+1)
dist[0] = 0
hq = []
prev = [(inf,inf)]*(N+1)
heappush(hq,(0,0,1,0))
R = -1
vis = set()
while hq:
    r,c,v,pv = heappop(hq)
    if dist[v] != inf: continue
    prev[v] = (pv,c)
    if (r,c) not in vis:
        R += 1
        vis.add((r,c))
    dist[v] = (dist[pv]*10 + c) % mod
    for v2,c2 in G[v]:
        if dist[v2] != inf: continue
        heappush(hq,(R,c2,v2,v))
print("\n".join(map(str,dist[2:])))