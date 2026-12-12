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
#//////////////////////////
N = ii()
A = [-1]+li()
S = ["R"]
for i in range(1,N+1):
    if A[i] == i-1: S.append("L")
    elif A[i] == i+1: S.append("R")
    elif A[i] == -1: S.append("$")
    else: S.append("X")
if S.count("X") >= 2: exit(print(0))
elif S.count("X"):
    idx = S.index("X")
    for i in range(idx+1,N+1):
        if S[i] == "R": exit(print(0))
    for i in range(idx):
        if S[i] == "L": exit(print(0))
    exit(print(1))
if "L" in S:
    l = S.index("L")
    for i in range(l,N+1):
        if S[i] == "R":
            exit(print(0))
    for r in reversed(range(l)):
        if S[r] == "R": break
else:
    l = N+1
    for r in reversed(range(l)):
        if S[r] == "R": break
for i in range(r):
    if S[i] == "L":
        exit(print(0))
ans = 0
x = l-r-1
# RRRRLLLL
for i in range(x+1):
    if r+i == 0: continue
    if r+i == N: continue
    ans += 1
# X
for i in range(r+1,l):
    cnt = N
    if i > 1: cnt -= 1 #Lの分
    if i < N: cnt -= 1
    ans += cnt
    ans %= mod
print(ans)