import sys,math;sys.setrecursionlimit(10**9)
import pypyjit
pypyjit.set_param('max_unroll_recursion=-1')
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
N = ii()
G = [[] for _ in range(N+1)]
for i in range(2,N+1):
    G[ii()].append(i)
def dfs(v):
    if len(G[v]) == 0: return 1
    mi,mx = inf,-inf
    for v2 in G[v]:
        res = dfs(v2)
        mi = min(mi,res)
        mx = max(mx,res)
    return mi + mx + 1
print(dfs(1))