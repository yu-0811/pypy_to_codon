# library: https://github.com/yu-0811/competitive-programming-library
import sys,math;sys.setrecursionlimit(10**9)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
#from more_itertools import distinct_permutations,distinct_combinations
readline = sys.stdin.buffer.readline
def input():return sys.stdin.readline().rstrip()
def ii(): return int(input())
def ms(): return map(int, input().split())
def li(): return list(map(int,input().split()))
inf = pow(10,18)
mod = 998244353
#//////////////////////////
def solve():
    N,W = ms()
    X = [[] for _ in range(62)]
    for _ in range(N):
        x,y = ms()
        X[x].append(y)
    ans = 0
    for x in range(W.bit_length()):
        X[x].sort()
        if W % 2 and X[x]:
            ans += X[x][-1]
            X[x].pop()
        for i in range(len(X[x])-1,-1,-2):
            tmp = X[x][i]
            if i-1 >= 0:
                tmp += X[x][i-1]
            X[x+1].append(tmp)
        W >>= 1
    print(ans)
for _ in range(ii()): solve()