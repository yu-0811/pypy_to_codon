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
# 切り上げ除算
def ceilDiv(p: int, q: int) -> int:
    return (p + q - 1) // q
N,M,K = ms()
X,Y = ms()
A = li()
B = li()
ans = 0
tmp = 0
A.sort()
B.sort()
acc = [0]+ list(accumulate(A))
for i in range(M+1):
    z = X + K*Y
    idx = bisect_right(acc,z)
    # print(i,idx)
    ans = max(ans, idx+i-1)
    if i < M:
        if B[i] <= K*Y:
            c = ceilDiv(B[i],K)
            assert c <= Y
            X += c*K - B[i]
            Y -= c
            assert Y >= 0
        else:
            break
print(ans)