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
#/////////////////////////////////
S = input()
ans = 0
dp = [0]*(4)
dp[3] = 1
su = 1
for i in range(len(S)):
    tmp = (su - dp[ord(S[i])-ord('a')])%mod
    su += tmp
    su %= mod
    dp[ord(S[i])-ord('a')]+= tmp
    dp[ord(S[i])-ord('a')]%= mod
print(su-1)