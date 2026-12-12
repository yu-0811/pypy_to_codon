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
from time import time
start = time()
N,M = ms()
from array import array
G = [array('i') for i in range(N)]
for i in range(M):
    a,b = ms()
    a -= 1
    b -= 1
    G[a].append(b)
    G[b].append(a)
D = []
S = input()
for i in range(N):
    if S[i] == "D":
        D.append(i)
def solve(start):
    dist = [inf]*N
    que = deque()
    for s in start:
        dist[s] = 0
        que.append(s)
    while que:
        v = que.popleft()
        for v2 in G[v]:
            if dist[v2] > dist[v]+1:
                dist[v2] = dist[v]+1
                que.append(v2)
    return dist
from random import randint
C = [-1]*N
ans = [inf]*N
for _ in range(30):
    S1 = []
    S2 = []
    # 安全な頂点に01を割り当てる
    # 最適解のパスの両端が0-1になるのは1/2だから
    # 1/2で最適解が得られる
    for i in range(N):
        if S[i] == "S":
            if randint(0,1) == 0:
                S1.append(i)
            else:
                S2.append(i)
    d1,d2 = solve(S1),solve(S2)

    for v in D:
        ans[v] = min(ans[v], d1[v]+d2[v])
ANS = [ans[d] for d in D]
print("\n".join(map(str,ANS)))