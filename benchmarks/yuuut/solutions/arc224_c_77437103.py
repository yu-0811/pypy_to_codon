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
def solve():
    N,M = ms()
    G = [[] for _ in range(N+1)]
    for _ in range(M):
        u,v = ms()
        G[u].append(v)
        G[v].append(u)

    A = [-1]*(N+1)
    A[1] = 0
    def dfs(v):
        for v2 in G[v]:
            if A[v2] == -1:
                A[v2] = A[v]+1
                dfs(v2)
    dfs(1)
    print(*A[1:])
for _ in range(ii()): solve()