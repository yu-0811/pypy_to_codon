import sys,math;sys.setrecursionlimit(10**6)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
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
def solve():
    N = ii()
    P = [-1,-1]+li()
    G = [[] for _ in range(N+1)]
    for i in range(2,N+1):
        G[P[i]].append(i)
    sub = [1]*(N+1)
    def dfs1(v,G):
        tmp = 0
        for v2 in G[v]:
            tmp += dfs1(v2,G)
        sub[v] += tmp
        return sub[v]
    dfs1(1,G)
    def dfs(v,z,ans,G):
        if z > 0:
            ans += 1
            z -= 1
        C = []
        for v2 in G[v]:
            C.append((sub[v2],v2))
        if len(C) == 0: return ans
        S = 0
        m = -inf
        i = 0
        for s,v in C:
            if m < s:
                m = s
                i = v
            S += s
        S -= m
        if S+z >= m:
            return ans + (S+m+z)//2
        else:
            return dfs(i,z+S,ans,G)

    print(dfs(1,0,0,G))
for _ in range(ii()): solve()