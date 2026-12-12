import sys,math;sys.setrecursionlimit(10**9)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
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
N,M,K = ms()
A = [0] + li()
B = [0] + li()
accA = list(accumulate(A))
accB = list(accumulate(B))
ans = 0
for i in range(N+1):
    if accA[i] > K: break
    ans = max(ans, i + bisect_right(accB, K - accA[i]) - 1)
print(ans)