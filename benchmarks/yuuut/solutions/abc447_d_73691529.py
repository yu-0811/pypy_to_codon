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
N = len(S)
i,k = 0,0
while i < N and S[i] != "A": i+=1
k = i+1
while k < N and S[k] != "C": k+= 1
ans = 0
for j in range(i+1,N):
    if i >= N or k >= N: break
    if i > j: continue
    while k < N and (k <= j or S[k] != "C"): k+= 1
    if S[j] == "B":
        ans += 1
        assert i < j < k
        i += 1
        k += 1
        while i < N and S[i] != "A": i+=1
        while k < N and (S[k] != "C" or k <= i): k+= 1
print(ans)