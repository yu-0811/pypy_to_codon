# oj t -c "python3 main.py"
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
#/////////////////////////////////
N,Q = ms()
parent = [N+i for i in range(N+1)]
for _ in range(Q):
    c,p = ms()
    parent[c] = p
ans = [0]*(N+1)
G = [[] for _ in range(2*N+2)]
for i in range(1,N+1):
    G[parent[i]].append(i)
# print(parent[1:])
def dfs(v):
    cnt = 1 if v <= N else 0
    for v2 in G[v]:
        cnt += dfs(v2)
    return cnt
for i in range(N+1,2*N+1):
    print(dfs(i),end=" ")