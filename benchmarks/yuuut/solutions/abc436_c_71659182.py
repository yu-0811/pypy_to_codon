# oj t -c "python3 main.py"
import sys,math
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
N,M = ms()
ans = 0
used = set()
for _ in range(M):
    i,j = ms()
    f = True
    for di,dj in [(0,1),(1,0),(0,0),(1,1)]:
      ni,nj = i+di,j+dj
      if 0<=ni<N and 0<=nj<N:
          if (ni,nj) in used:
              f = False
              break
    if f:
        ans += 1
        for di,dj in [(0,1),(1,0),(0,0),(1,1)]:
            ni,nj = i+di,j+dj
            if 0<=ni<N and 0<=nj<N:
                used.add((ni,nj))
print(ans)