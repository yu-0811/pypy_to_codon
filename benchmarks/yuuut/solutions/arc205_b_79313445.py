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
N,M = ms()
cnt = [0]*(N+1)
for _ in range(M):
    u,v = ms()
    cnt[u] += 1
    cnt[v] += 1
ans = 0
for i in range(1,N+1):
    if cnt[i]%2 == (N-1)%2: ans += N-1
    else: ans += N-2
print(ans//2)