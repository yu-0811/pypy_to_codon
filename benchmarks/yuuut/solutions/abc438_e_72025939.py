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
if len(sys.argv) == 2: sys.stdin = open(sys.argv[1])
N,Q = ms()
A = li()
SUM = [[0]*N for _ in range(35)]
nex = [[0]*N for _ in range(35)]
for j in range(N):
  SUM[0][j] = j+1
  nex[0][j] = A[j]-1
for i in range(1,35):
  for j in range(N):
    SUM[i][j] = SUM[i-1][j] + SUM[i-1][nex[i-1][j]]
    nex[i][j] = nex[i-1][nex[i-1][j]]
for _ in range(Q):
    t,b = ms()
    ans = 0
    ind = b-1
    i = 0
    while t:
        if t&1:
            ans += SUM[i][ind]
            ind = nex[i][ind]
        t >>= 1
        i += 1
    print(ans)