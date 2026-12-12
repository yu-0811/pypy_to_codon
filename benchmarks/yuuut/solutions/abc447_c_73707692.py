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
T = input()
N = len(S)
ans = 0
i = 0
j = 0
while j < len(T):
    if i >= N:
        f = True
        for jj in range(j,len(T)):
            if T[jj] != "A": f = False
        exit(print(ans + (len(T) - j) if f else -1))
    if S[i] != T[j]:
        if S[i] == "A":
            i += 1
            ans += 1
        elif T[j] == "A":
            j += 1
            ans += 1
        else:
            exit(print(-1))
    else:
        i += 1
        j += 1
f = True
for ii in range(i,N):
    if S[ii] != "A":
        f = False
if f or i == N:
    print(ans + (N - i))
else:
    print(-1)