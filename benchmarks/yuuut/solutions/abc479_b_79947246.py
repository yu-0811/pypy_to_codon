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
S = input()
def run_length_compression(S: str):
    res = []
    tmp = S[0]
    cnt = 1
    for i in range(1, len(S)):
        if S[i] == tmp:
            cnt += 1
        else:
            res.append((tmp, cnt))
            tmp = S[i]
            cnt = 1
    res.append((tmp, cnt))
    return res
ans = 0
for t,c in run_length_compression(S):
    if t == "R":
        ans = max(ans,c)
print(ans)