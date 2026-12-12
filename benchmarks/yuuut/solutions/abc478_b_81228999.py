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
N,V = ms()
W = li()
W = [(i+1,W[i]) for i in range(N)]
ans = 0
for comb in combinations(W,3):
    v,w = 0,0
    for vv,ww in comb:
        v += vv
        w += ww
    if v <= V:
        ans = max(ans,w)
print(ans)