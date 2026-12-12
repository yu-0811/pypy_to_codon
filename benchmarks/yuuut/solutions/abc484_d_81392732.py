# library: https://github.com/yu-0811/competitive-programming-library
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
def run_length_compression(S: str):
    res = []
    tmp = S[0]
    it = iter(S)
    next(it)
    cnt = 1
    for s in it:
        if s == tmp:
            cnt += 1
        else:
            res.append((tmp, cnt))
            tmp = s
            cnt = 1
    res.append((tmp, cnt))
    return res
N = ii()
A = li()
res = run_length_compression(A)
Sum = 0
cnt = [0]*(N+1)
cnt2 = [0]*(N+1)
ans = 1
for t,c in res:
    ans += Sum - cnt[t]
    Sum += c
    cnt[t] += c
    cnt2[t] += 1

print(ans)