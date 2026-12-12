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
N,Q = ms()
LR = [[] for i in range(Q+1)]
for i in range(Q):
    l,r,x = ms()
    l -= 1
    r -= 1
    LR[x].append((l,r))
ans = [0]*(N+1)
for x in range(1,Q+1):
    LR[x].sort()
    tl,tr = -1,-1
    for l,r in LR[x]:
        if tr < l:
            if tl != -1:
                ans[tl] += 1
                ans[tr+1] -= 1
            tl,tr = l,r
        else:
            tr = max(r,tr)
    if tl != -1:
        ans[tl] += 1
        ans[tr+1] -= 1
ans = list(accumulate(ans))
print(*ans[:N])