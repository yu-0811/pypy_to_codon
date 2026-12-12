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
"""
最大64とかじゃね
等差もそんな大きくできないのでは
sqrt(N)からは長さ1しかできない
長さ3以上じゃないといけないらしい
3乗根まででいい -> 最初を探索でいいのでは
最初sで等差と長さを考える
長さlにできるのは等差どこからどこまでですか？は二分探索できそう
"""
N = ii()
def judge(mid,s,l):
    # しょこうs等差mid長さl
    tmp = s
    prod = 1
    for _ in range(l):
        prod *= tmp
        if prod > N:
            return False
        tmp += mid
    return True
def megru_bisect(ng, ok, s, l):
    while abs(ok - ng) > 1:
        mid = (ok + ng) // 2
        if judge(mid,s,l):  # 条件を満たすなら
            ok = mid
        else:
            ng = mid
    return ng, ok
ans = 0
for s in range(1,N+1):
    if s*s*s>N: break
    ng = math.isqrt(N//(2*s))+1
    for l in range(3,65):
        if not judge(1,s,l): break
        ng,ok = megru_bisect(ng,0,s,l)
        ans += ok
        if ok == 0:
            break
print(ans)