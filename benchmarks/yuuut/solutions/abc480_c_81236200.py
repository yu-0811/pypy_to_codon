# library: https://github.com/yu-0811/competitive-programming-library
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
# 切り上げ除算
def ceilDiv(p: int, q: int) -> int:
    return (p + q - 1) // q
N,K,T = ms()
A = li()
A.sort()
if A[-1] < T:
    A.append(T)
    N += 1
else:
    for i in range(N):
        if A[i] > T:
            A[i] = T
ans = ceilDiv(A[0],K)
for i in range(N-1):
    if A[i+1] > T: break
    ans += ceilDiv(max(0,A[i+1]-(A[i]+K)),K)
print(ans)