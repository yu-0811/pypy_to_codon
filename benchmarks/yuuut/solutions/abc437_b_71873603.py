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
H,W,N = ms()
A = [li() for _ in range(H)]
B = [ii() for _ in range(N)]
ans = 0
for i in range(H):
    cnt = 0
    for j in range(W):
        cnt += A[i][j] in B
    ans = max(ans,cnt)
print(ans)