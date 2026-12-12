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
def solve():
    N,Z = ms()
    W,V = [0],[0]
    for _ in range(N):
        w,v = ms()
        W.append(w)
        V.append(v)
    WW = list(accumulate(W))
    VV = list(accumulate(V))

    def dfs(i,z,c):
        if i == 0:
            return c
        if WW[i] <= z:
            return c+VV[i]
        res = c
        res = max(res, dfs(i-1,z,c))
        if W[i] <= z:
            res = max(res, dfs(i-1,z-W[i],c+V[i]))
        return res
    print(dfs(N,Z,0))
for _ in range(ii()):solve()