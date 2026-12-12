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
S = [input() for i in range(5)]
ans = inf
for i in range(5):
    cnt = 0
    for j in range(5):
        if S[i][j] == ".":
            cnt += 1
    ans = min(ans,cnt)
for j in range(5):
    cnt = 0
    for i in range(5):
        if S[i][j] == ".":
            cnt += 1
    ans = min(ans,cnt)
cnt = 0
for i in range(5):
    if S[i][i] == ".":
        cnt += 1
ans = min(ans,cnt)
cnt = 0
for i in range(5):
    if S[i][4-i] == ".":
        cnt += 1
ans = min(ans,cnt)
print(ans)