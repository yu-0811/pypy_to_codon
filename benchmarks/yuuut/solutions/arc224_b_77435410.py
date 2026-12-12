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
def solve():
    N = ii()
    n = math.isqrt(N)
    ans = n*(n-1)*2 if n != 1 else 0
    rest = N - n*n
    # print(rest,N)
    m = min(n,rest)
    ans += m + max(0,m-1)
    # print(ans)
    # print(rest,m,ans)
    rest -= m
    if rest > 0:
        ans += rest + rest-1
    print(ans)
for _ in range(ii()): solve()