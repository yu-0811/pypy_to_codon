import sys,math
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
#from more_itertools import distinct_permutations,distinct_combinations
def ii():return int(input())
def ms():return list(map(int,input().split()))
def li():return list(map(int,input().split()))
inf = pow(10,18); mod = 998244353
#/////////////////////////////////
H,W = ms()
S = [input() for _ in range(H)]
base = ord("a")
A = [[] for _ in range(26)]
used = [False]*26
for i in range(H):
    for j in range(W):
        if S[i][j] != "." and S[i][j] != "#":
            A[ord(S[i][j])-base].append((i,j))
h = []
heappush(h,(0,0,0))
dist = [[inf]*W for _ in range(H)]
dist[0][0] = 0
while h:
    d,i,j = heappop(h)
    if d > dist[i][j]: continue
    if dist[H-1][W-1] <= dist[i][j]: continue
    for di,dj in [(0,1),(1,0),(0,-1),(-1,0)]:
      ni,nj = i+di,j+dj
      if 0<=ni<H and 0<=nj<W and S[ni][nj] != "#":
          if dist[ni][nj] > d+1:
              dist[ni][nj] = d+1
              heappush(h,(d+1,ni,nj))
    s = ord(S[i][j]) - base
    if S[i][j] != "." and S[i][j] != "#" and not used[s]:
        used[s] = True
        for ni,nj in A[s]:
            if dist[ni][nj] > d+1:
                dist[ni][nj] = d+1
                heappush(h,(d+1,ni,nj))
print(dist[H-1][W-1] if dist[H-1][W-1] < inf else -1)