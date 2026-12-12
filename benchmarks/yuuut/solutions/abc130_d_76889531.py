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
N,K = ms()
A = li()
ans = 0
r = 0
tmp = 0
for l in range(N):
    r = max(l,r)
    while r < N and tmp + A[r] < K:
        tmp += A[r]
        r += 1
    # print(tmp,r)
    ans += N - r
    if r > l:
        tmp -= A[l]
print(ans)