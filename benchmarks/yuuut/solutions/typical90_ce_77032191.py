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
    a,b = ms()
    G[a].append(b)
    G[b].append(a)
B = int(math.sqrt(2*M))
GB = [[] for _ in range(N+1)]
for i in range(1,N+1):
    for v in G[i]:
        if len(G[v]) >= B:
            GB[i].append(v)
last = [-1]*(N+1)
color = [1]*(N+1)
query = []
for _ in range(ii()):
    x,y = ms()
    query.append(y)

    if len(G[x]) >= B:
        print(color[x])
    else:
        ans = color[x]
        i = last[x]
        for v in G[x]:
            if i < last[v]:
                i = last[v]
                ans = query[last[v]]
        print(ans)

    last[x] = _
    color[x] = y
    for v in GB[x]:
        color[v] = y