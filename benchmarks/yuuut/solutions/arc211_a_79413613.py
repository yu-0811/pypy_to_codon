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
"""
1-9,2-9,3-7,4-6,5-5は隣接できない
"""
def solve():
    A = [0]+li()
    if A[5] == 0:
        g = 0
        f = 0
        for i in range(1,5):
            if A[i] > 0 and A[10-i] > 0:
                g += 1
            elif A[i] > 0 and A[10-i] > 0:
                f += 1
        if g == 1 and f == 0:
            print(1)
        else:
            print(0)
    else:
        S = sum(A)-A[5]
        print(max(0, A[5]-1 - S))
for _ in range(ii()):solve()