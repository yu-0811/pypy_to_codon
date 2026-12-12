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
def solve():
    N,M = ms()
    edge = [li() for _ in range(M)]
    W = ii()
    # G[i][w] = 頂点iで曜日wのとき
    G = [[[] for _ in range(W)] for _ in range(N+1)]
    S = [-1]+[input() for _ in range(N)]
    for i in range(1,N+1):
        for j in range(W):
            if S[i][(j+1)%W]=="o":
                G[i][j].append(i)
            if S[i][(j+1)%W]=="o":
                G[i][j].append(i)
    for u,v in edge:
        for j in range(W):
            if S[v][(j+1)%W]=="o":
                G[u][j].append(v)
            if S[u][(j+1)%W]=="o":
                G[v][j].append(u)
    v,j = 1,0
    vis = [[False]*W for _ in range(N+1)]
    fin = [[False]*W for _ in range(N+1)]
    ans = False
    def dfs(v,j):
        # print(G[v][j],(j+1)%W)
        vis[v][j] = True
        for nv in G[v][j]:
            # print(nv,fin[nv][(j+1)%W],vis[nv][(j+1)%W])
            if vis[nv][(j+1)%W] and fin[nv][(j+1)%W]==False:
                global ans
                # print('YYYYYYYYYYYYYYYYY')
                ans = True
                return True
            if vis[nv][(j+1)%W]: continue
            # print(v,nv,(j+1)%W)
            if dfs(nv,(j+1)%W):
                return True
        fin[v][j] = True
        return False
    # print(G[1])
    # for v in range(1,N+1):
    #     print(G[v])
    for v in range(1,N+1):
        if vis[v][0]: continue
        if dfs(v,0):
            print('Yes')
            return
    #     print()
    # print(ans)
    print('No')
    # while vis[v][j]==False:
    #     nv = -1
    #     for u in G[v][j]:
    #         if vis[u][(j+1)%W]==False:
    #             continue
    #         nv = u
    #         break
    #     if nv == -1:
    #     v = nv
    #     j = (j+1)%W

for _ in range(ii()): solve()