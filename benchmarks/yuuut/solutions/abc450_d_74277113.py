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
N,K = ms()
A = li()
for i in range(N): A[i] %= K
A.sort()
ans = inf
idx = 0
for j in range(N+1):
    ans = min(ans,abs(A[idx]-A[-1]))
    A.append(A[idx]+K)
    idx += 1
print(ans)