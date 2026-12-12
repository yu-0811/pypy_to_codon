# library: https://github.com/yu-0811/competitive-programming-library
import sys,math;sys.setrecursionlimit(10**9)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product,chain
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
from array import array
from random import getrandbits
#from more_itertools import distinct_permutations,distinct_combinations
def input():return sys.stdin.readline().rstrip()
def ii(): return int(input())
def ms(): return map(int, input().split())
def li(): return list(map(int,input().split()))
inf = pow(10,18)
mod = 998244353
#//////////////////////////
N = ii()
# dp[i] = レベルiのmax体力
dp = [inf]*(N+1)
dp[1] = 0
for _ in range(N-1):
    l,p = ms()
    for i in reversed(range(l+1,N+1)):
        dp[i] = min(dp[i], dp[i-1]+p)
l,p = ms()
ans = inf
for i in reversed(range(l,N+1)):
    ans = min(ans, dp[i]+p)
print(ans if ans < inf else -1)