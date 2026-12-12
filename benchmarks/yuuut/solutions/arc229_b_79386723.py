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
def solve():
    N = ii()
    A = li()
    X = [0]*N
    ans = 1 if max(A) > 0 else 0
    for i in range(N-1):
        if A[i] < 2*A[i+1]:
            print(-1)
            return
        ans = max(ans,A[i] - 2*A[i+1])
    print(ans)
    # # 最後の分だけ足す
    # X[0] += pow(2,N-1) * A[N-1]
    # for i in range(N-1):
    #     # i+1との差分だけ足す
    #     d = A[i] - 2*A[i+1]
    #     for j in range(d):
    #         X[j] += pow(2,i)
    # for i in range(N):
    #     x = X[i]
    #     for j in range(N):
    #         A[j] -= x
    #         x //= 2
    # assert all(A[i] == 0 for i in range(N))
for _ in range(ii()): solve()