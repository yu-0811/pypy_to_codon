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
N,M,Y = ms()
G = [[] for _ in range(N+2)]
for _ in range(M):
    u,v,t = ms()
    G[u].append((v,t))
    G[v].append((u,t))
X = [-1]+li()
for i in range(1,N+1):
    G[i].append((N+1,X[i]))
    G[N+1].append((i,X[i]+Y))
pq = []
dist = [inf]*(N+2)
dist[1] = 0
heappush(pq,(0,1))
while pq:
    c,v = heappop(pq)
    if dist[v] < c: continue
    for v2,t in G[v]:
        if dist[v2] > dist[v]+t:
            dist[v2] = dist[v]+t
            heappush(pq,(dist[v2],v2))
print(*dist[2:N+1],sep=" ")