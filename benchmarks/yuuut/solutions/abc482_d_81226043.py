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
N = ii()
if N == 1:
    exit(print(0))
X = li()
for k in range(N):
    ans = inf
    if k > 0:
        mid = (X[k]+X[k-1])//2
        move = abs(X[k]-mid)
        tmp = move + max(abs((X[0]+move)-mid), abs((X[-1]-move)-mid)) //2
        ans = min(ans,tmp)
    if k < N-1:
        mid = (X[k]+X[k+1])//2
        move = abs(X[k]-mid)
        tmp = move + max(abs((X[0]+move)-mid), abs((X[-1]-move)-mid)) //2
        ans = min(ans,tmp)
    print(ans)