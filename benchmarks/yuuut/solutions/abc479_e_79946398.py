import sys,math;sys.setrecursionlimit(10**9)
import pypyjit
pypyjit.set_param('max_unroll_recursion=-1')
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
#from more_itertools import distinct_permutations,distinct_combinations
readline = sys.stdin.buffer.readline
def input():return sys.stdin.readline().rstrip()
def ii(): return int(input())
def ms(): return map(int, input().split())
def li(): return list(map(int,input().split()))
inf = pow(10,18)
mod = 998244353
#//////////////////////////
N = ii()
G = [[] for _ in range(N+1)]
AB = []
for _ in range(N-1):
    a,b = ms()
    G[a].append(b)
    G[b].append(a)
    AB.append((a,b))
sub = [1]*(N+1)
vis = [False]*(N+1)
def dfs(v):
    vis[v] = True
    for v2 in G[v]:
        if vis[v2]: continue
        dfs(v2)
        sub[v] += sub[v2]

S = -1
for i in range(1,N+1):
    if len(G[i]) == 1:
        dfs(i)
        S = i
        break
P = [0]*(N+1)
for i,(a,b) in enumerate(AB):
    i += 1
    if sub[a] < sub[b]:
        a,b = b,a
    if sub[b] >= N//2+1:
        P[b] += i
    else:
        P[S] += i
        P[b] -= i
vis = [False]*(N+1)
def dfs(v):
    vis[v] = True
    for v2 in G[v]:
        if vis[v2]: continue
        P[v2] += P[v]
        dfs(v2)
dfs(S)
print(*P[1:])