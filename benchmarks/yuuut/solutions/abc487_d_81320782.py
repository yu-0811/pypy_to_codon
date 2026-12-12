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
inf = pow(10,18)+100
mod = 998244353
#//////////////////////////
"""
T_iが黒く塗られるようなkの組集合をP_iとしたとき、すべてのP_iに存在する組がありますか？
"""
N,M = ms()
S = [[] for i in range(10**6+1)]
T = [[] for i in range(10**6+1)]
TS = set()
SR,TR = set(),set()
for i in range(N):
    r,c = ms()
    S[r].append(c)
    SR.add(r)
for i in range(M):
    r,c = ms()
    T[r].append(c)
    TR.add(r)
    TS.add((r,c))
SR = list(SR)
SR.sort()
TR = list(TR)
TR.sort()
for r in SR: S[r].sort()
for r in TR: T[r].sort()
vis = set()
def up(S,T):
    dr = SR[0] -TR[0]
    dc = S[SR[0]][0] - T[TR[0]][0]
    for r in SR:
        for c in S[r]:
            nr,nc = r-dr,c-dc
            if not (nr,nc) in TS:
                return (-inf,-inf)
            vis.add((nr,nc))
    return (dr,dc)

def doen(S,T):
    dr = SR[-1] - TR[-1]
    dc = S[SR[-1]][-1] - T[TR[-1]][-1]
    # print(dr,dc)
    for r in SR:
        for c in S[r]:
            nr,nc = r-dr,c-dc
            # print("!!",nr,nc)
            if not (nr,nc) in TS:
                return (-inf,-inf)
            vis.add((nr,nc))
    return (dr,dc)
res1 = up(S,T)
res2 = doen(S,T)
# print(res1)
# print(res2)
# print(vis)
if res1 != (-inf,-inf) and res2 != (-inf,-inf) and len(vis) == M:
    print(2)
    print(-res1[0],-res1[1])
    print(-res2[0],-res2[1])
else:
    print(-1)