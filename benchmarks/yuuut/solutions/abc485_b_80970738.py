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
N,M = ms()
S = [input() for i in range(N)]
for i in range(N):
    if all(s=="x" for s in S[i]):
        exit(print("Faucet",i+1))
for j in range(M):
    ok = True
    for i in range(N):
        if S[i][j] == "o":
            ok = False
    if ok:
        exit(print("Drain",j+1))