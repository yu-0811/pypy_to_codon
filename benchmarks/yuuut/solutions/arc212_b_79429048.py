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
#//////////////////////////
"""
辺の数は6
x_1=y_1なら答えはc_1
"""
N,M = ms()
G = [[] for _ in range(N+1)]
XYC = [li() for _ in range(M)]
for x,y,c in XYC:
    G[x].append((y,c))
x,y,c = XYC[0]
if x == y:
    exit(print(c))
que = [(c,y)]
dist = [inf]*(N+1)
while que:
    d,v = heappop(que)
    # print(d,v)
    if dist[v] < d: continue
    for v2,c in G[v]:
        if dist[v2] > d + c:
            dist[v2] = d+c
            heappush(que,(dist[v2],v2))
print(dist[x] if dist[x] != inf else -1)