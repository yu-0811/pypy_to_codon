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
S = input()
R = li()
i = 0
ans = 0
while i < N and S[i] == "#": i += 1
j = N-1
while j >= 0 and S[j] == "#": j -= 1
S = S[i:j+1]
R = R[i:j+1]
N = len(S)
W,B = [],[]
i = 1
prev = S[0]
mx = R[0]
while i < N:
    if prev != S[i]:
        if prev == ".":
            W.append(mx)
        else:
            B.append(mx)
        prev = S[i]
        mx = R[i]
    mx = max(mx, R[i])
    i += 1
if prev == ".":
    W.append(mx)
else:
    B.append(mx)
wcnt = []
bcnt = []
i = 0
k = 0
cnt = 0
prev = S[0]
while i < N:
    if prev != S[i]:
        if prev == ".":
            wcnt.append(cnt)
        else:
            bcnt.append(cnt)
            k += 1
        prev = S[i]
        cnt = 0
    if prev == "." and W[k] == R[i]:
        cnt += 1
    if prev == "#" and B[k] == R[i]:
        cnt += 1
    i += 1
if prev == ".":
    wcnt.append(cnt)
else:
    bcnt.append(cnt)
ans = 0
if max(W) == max(B):
    w = max(W)
    mb = max(B)
    for i in range(len(B)):
        if W[i] == w or W[i+1] == w or B[i] == mb:
            ans += wcnt[i] * wcnt[i+1]
elif max(W) >= max(B):
    w = max(W)
    for i in range(len(B)):
        if W[i] == w or W[i+1] == w:
            ans += wcnt[i] * wcnt[i+1]
else:
    ans = 0
    mb = max(B)
    for i in range(len(B)):
        if B[i] == mb:
            ans += wcnt[i] * wcnt[i+1]
print(ans)