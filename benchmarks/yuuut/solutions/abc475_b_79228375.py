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
A = li()
ans = [0,0,0]
for a in A:
    if a%1000==0: continue
    a %= 1000
    a = 1000 - a
    ans[2] += a//100
    a %= 100
    ans[1] += a//10
    a %= 10
    ans[0] += a
print(" ".join(map(str,ans)))