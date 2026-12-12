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
"""
A_{i,j}が種類数に寄与する回数
k<iではA_{i,j}でない要素を選ぶとする
"""
N,M = ms()
ans = 0
acc = [1]*(N*M+1)
for i in range(N):
    A = li()
    cnt = [0]*(N*M+1)
    for j in range(M):
        a = A[j]
        tmp = acc[a] * pow(M,N-i-1,mod)
        tmp %= mod
        ans += tmp
        ans %= mod
        cnt[a] += 1
    for a in range(1,N*M+1):
        acc[a] *= (M - cnt[a])
        acc[a] %= mod
print(ans)