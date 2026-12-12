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
N = ii()
ans = [[-1]*N for _ in range(N)]
ans[0][(N-1)//2]=1
r,c = 0,(N-1)//2
k = 1
for _ in range(N**2-1):
    nr,nc = (r-1)%N, (c+1)%N
    if ans[nr][nc] == -1:
        ans[nr][nc] = k+1
        r,c = nr,nc
    else:
        ans[(r+1)%N][c] = k+1
        r = (r+1)%N
    k += 1
for i in range(N): print(*ans[i])