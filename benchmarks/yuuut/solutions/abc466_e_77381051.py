import sys,math;sys.setrecursionlimit(10**9)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
#from more_itertools import distinct_permutations,distinct_combinations
readline = sys.stdin.buffer.readline
def input():return sys.stdin.readline().rstrip()
def ii(): return int(input())
def ms(): return map(int, input().split())
def li(): return list(map(int,input().split()))
inf = pow(10,18)
mod = 998244353
#//////////////////////////
# ランレングス圧縮して表の数と裏の数がそれぞれ最大K個
N,K = ms()
dp = [[-inf,-inf] for _ in range(K+1)]
dp[0] = [0,-inf]
for _ in range(N):
    a,b = ms()
    ndp = [[-inf,-inf] for _ in range(K+1)]
    for k in range(K+1):
        ndp[k][0] = max(dp[k])+a
        ndp[k][1] = dp[k][1]+b
        if k > 0:
            ndp[k][1] = max(ndp[k][1], dp[k-1][0]+b)
    dp = ndp[:]
    # print(dp)
print(max(max(d) for d in dp))