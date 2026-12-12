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
ans = [0]*N
for _ in range(M):
    idx = inf
    T = input()
    cnt = 0
    for i in range(N):
        if S[i] == T:
            ans[i] += 1
            cnt = -inf
            break
        if abs(len(T)-len(S[i])) != 0: continue
        diff = 0
        for j in range(min(len(T),len(S[i]))):
            if S[i][j] != T[j]:
                diff += 1
        if diff == 1:
            cnt += 1
            idx = i
    if cnt == 1:
        ans[idx] += 1
print(*ans,sep="\n")