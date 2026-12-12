# oj t -c "python3 main.py"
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
if len(sys.argv) == 2: sys.stdin = open(sys.argv[1])
N,M = ms()
S = input()
T = input()
def solve(s):
    cnt = 0
    for i in range(len(s)):
        ss = int(s[i])
        t = int(T[i])
        while ss != t:
            t += 1
            t %= 10
            cnt += 1
    return cnt
ans = inf
for i in range(N-M+1):
    ans = min(ans,solve(S[i:i+M]))
print(ans)