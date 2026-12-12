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
N = ii()
A = li()
ans = 0
L,R = defaultdict(int),defaultdict(int)
def init():
    global R,L
    L,R = defaultdict(int),defaultdict(int)
    for i in range(N):
        R[A[i]] += 1
init()
# j<i<k
for i in range(N):
    R[A[i]] -= 1
    if A[i]%7 == 0:
        a = A[i]//7
        j = a*5
        k = a*3
        ans += L[j]*R[k]
    L[A[i]] += 1
init()
# j<k<i
for k in range(N):
    R[A[k]] -= 1
    if A[k]%3 == 0:
        a = A[k]//3
        j = a*5
        i = a*7
        ans += L[j]*R[i]
    L[A[k]] += 1
init()
# k<i<j
for i in range(N):
    R[A[i]] -= 1
    if A[i]%7 == 0:
        a = A[i]//7
        k = a*3
        j = a*5
        ans += L[k]*R[j]
    L[A[i]] += 1
init()
# i<k<j
for k in range(N):
    R[A[k]] -= 1
    if A[k]%3 == 0:
        a = A[k]//3
        i = a*7
        j = a*5
        ans += L[i]*R[j]
    L[A[k]] += 1

print(ans)