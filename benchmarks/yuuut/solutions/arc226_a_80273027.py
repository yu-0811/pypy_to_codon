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
N = ii()
E = []
for _ in range(N):
    s,t = ms()
    E.append((s,1,_))
    E.append((t,0,_))
E.sort()
cnt = 0
T,A = -1,-1
for s,f,i in E:
    if f == 1:
        if T == -1:
            T = i
        elif A == -1:
            A = i
        else:
            exit(print(0))
    else:
        if T == i:
            T = -1
        else:
            assert A == i
            A = -1
        if T == A == -1:
            cnt += 1
print(pow(2,cnt,mod))