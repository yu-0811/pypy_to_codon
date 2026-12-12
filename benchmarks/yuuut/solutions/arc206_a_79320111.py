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
A = li()
cnt = [0]*(max(A)+1)
for a in A: cnt[a] += 1
ans = 1
i = 0
while i < N:
    j = i+1
    while j < N and A[j] == A[i]: j += 1
    c = j-i
    cnt[A[i]] -= c
    ans += N-j-cnt[A[i]]
    i = j
print(ans)