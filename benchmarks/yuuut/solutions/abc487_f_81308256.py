# library: https://github.com/yu-0811/competitive-programming-library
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
"""
葉から決めていけそう
dp[v][f] = vで親の辺を選んだ/選んでない
選ぶときは、子のうちコストが(選ばない-選ぶ)がでかいやつから選んでよさそう？
minとっていけばいい
"""
N,K = ms()
G = [[] for i in range(N)]
for i in range(N-1):
    u,v = ms()
    u -= 1
    v -= 1
    G[u].append(v)
    G[v].append(u)
C = li()
dp = [[inf,inf] for i in range(N)]
def dfs(v,pv):
    cost = []
    Sum = 0
    for v2 in G[v]:
        if v2 == pv: continue
        dfs(v2,v)
        cost.append(dp[v2][1] - dp[v2][0])
        Sum += dp[v2][1]
    cost.sort(reverse=True)

    dp[v][0] = Sum
    D = 0
    idx = 0
    for i in range(1,inf):
        for j in range(K):
            if idx+j >= len(cost): break
            D += cost[idx+j]

        dp[v][0] = min(dp[v][0], Sum-D + C[v]*i)
        idx += K
        if idx >= len(cost):
            break
    idx = -1
    D = 0
    for i in range(1,inf):
        for j in range(K):
            if idx+j == -1: continue
            if idx+j >= len(cost): break
            D += cost[idx+j]

        dp[v][1] = min(dp[v][1], Sum-D + C[v]*i)
        idx += K
        if idx >= len(cost):
            break
for i in range(N):
    if len(G[i]) == 1:
        dfs(i,-1)
        print(min(dp[i]))
        break