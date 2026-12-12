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
N = ii()
P = li()
C = li()
D = [[] for _ in range(N+1)]
for i in range(N):
    D[C[i]].append(P[i])
ans = 0
for i in range(1,N+1):
    dp = [inf]*(len(D[i])+1)
    dp[0] = 0
    for c in D[i]:
        idx = bisect_left(dp,c)
        dp[idx] = c
    lis = bisect_left(dp,inf-1)-1
    ans += (len(D[i]) - lis)*i
print(ans)