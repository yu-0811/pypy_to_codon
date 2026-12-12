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
A = [li() for _ in range(3)]
ans = 0
for ai in A[0]:
    for aj in A[1]:
        for ak in A[2]:
            if set([ai,aj,ak]) == set([4,5,6]):
                ans += 1
print(ans/6**3)