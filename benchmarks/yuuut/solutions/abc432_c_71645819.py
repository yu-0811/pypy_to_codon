# oj t -c "python3 main.py"
import sys,math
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
N,X,Y = ms()
A = li()
"""
maximize sum(y_i)
(A_i - y_i) * X + y_i * Y = W
A_iX - y_iX + y_iY = W
y_iY - y_iX = W - A_iX
y_i(Y - X) = W - A_iX
y_i = W - A_iX / (Y - X)
y_i は整数 -> W - A_iX % (Y - X) が 0
-> W = A_iX (mod Y-X)
-> W = A_1X = ... = A_NX (mod Y-X)
X * max(A_i) <= W <= Y * min(A_i) <- この間で Y-X の倍数で最大のやつを選ぶ
"""
Z = Y-X
r = (X * A[0]) % Z
MAX = Y * min(A)
W = MAX - ((MAX - r) % Z)
if W < X * max(A): exit(print(-1))
ans = 0
for i in range(N):
    if W % Z != (A[i] * X) % Z:
        exit(print(-1))
    ans += (W - A[i] * X) // Z
print(ans)