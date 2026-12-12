import sys,math;sys.setrecursionlimit(10**9)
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
K = ii()
ans = 0
for a in range(1,K):
    for b in range(1,K-a):
        c = K-b-a
        if c == 0: continue
        ans += (a-1)*(b-1)*(c-1)*(K-max(a,b,c))
        ans %= mod
print(ans)