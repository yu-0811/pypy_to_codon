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
    N,C = ms()
    S = [list(input()) for _ in range(N)]
    btm = [0]*N
    for j in range(N):
        for i in reversed(range(N)):
            if S[i][j] == "#":
                btm[j] = i
                break
    # print(btm)
    que = deque()
    que.append((N-1,C-1))
    dist = [[False] * N for _ in range(N)]
    dist[N-1][C-1] = True
    while que:
        i,j = que.popleft()
        # print(i,j)
        for di,dj in [(-1,0),(-1,1),(-1,-1)]:
            ni,nj = i+di,j+dj
            if not (0<=ni<N and 0<=nj<N): continue
            if dist[ni][nj]: continue
            if S[ni][nj] == ".":
                dist[ni][nj] = True
                que.append((ni,nj))
            elif btm[nj] <= ni:
                for ii in reversed(range(ni+1)):
                    S[ii][nj] = "."
                    if dist[ii][nj]: continue
                    dist[ii][nj] = True
                    que.append((ii,nj))
    ans = []
    for j in range(N):
        if dist[0][j]: ans.append("1")
        else: ans.append("0")
    print("".join(ans))
for _ in range(ii()): solve()