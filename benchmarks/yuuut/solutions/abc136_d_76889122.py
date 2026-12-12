import sys,math;sys.setrecursionlimit(10**9)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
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
S = input()
def doubling(dp, LEN, POW):
    for i in range(1, POW):
        for j in range(LEN):
            dp[i][j] = dp[i - 1][dp[i - 1][j]]
    return dp
dp = [[-1 for i in range(len(S))] for _ in range(70)]
for i in range(len(S)):
    if S[i] == "R": dp[0][i] = i+1
    else: dp[0][i] = i-1
dp = doubling(dp, len(S), 70)
def query(dp, j, k):
    """
    j から始めて k 回移動する
    """
    tmp = j
    i = 0
    while k:
        if k & 1:
            tmp = dp[i][tmp]
        k >>= 1
        i += 1
    return tmp
ans = [0]*len(S)
for i in range(len(S)):
    ans[query(dp, i, pow(2,69))] += 1
print(*ans)