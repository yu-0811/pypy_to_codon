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
def solve():
    N = ii()
    A = li()
    A.sort()
    B,C = [],[]
    for a in A[:-2]:
        if a%2:B.append(a)
        else:C.append(a)
    D1,D2 = [],[]
    while B or C:
        if B:D1.append(B.pop())
        if C:D1.append(C.pop())
    for a in A[:-2]:
        if a%2:B.append(a)
        else:C.append(a)
    while B or C:
        if C:D2.append(C.pop())
        if B:D2.append(B.pop())
    ans1,ans2 = 0,0
    D1 = [A[-1]]+D1+[A[-2]]
    D2 = [A[-1]]+D2+[A[-2]]
    for i in range(N-1):
        ans1 += (D1[i]+D1[i+1])//2
        ans2 += (D2[i]+D2[i+1])//2
    print(min(ans1,ans2))
    # print(D1,D2)
for _ in range(ii()): solve()