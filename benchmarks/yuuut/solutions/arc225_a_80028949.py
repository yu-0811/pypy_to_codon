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
N = ii()
X = [li() for _ in range(N)]
Y = [[inf]*N for _ in range(N)]
for i in range(N):
    for j in range(N):
        if X[i][j] == 1:
            Y[i][j] = 2
        elif X[i][j] == 2:
            Y[i][j] = 4
        elif X[i][j] == 3:
            Y[i][j] = 1
        else:
            Y[i][j] = 3
    print(*Y[i],sep=" ")