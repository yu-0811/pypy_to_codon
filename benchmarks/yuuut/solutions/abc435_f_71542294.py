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
class CartesianTree:
    def __init__(self, A):
        n = len(A)
        self.root = 0
        self.left = [-1]*n
        self.right = [-1]*n
        self.parent = [-1]*n
        st = [-1]*n
        st[0] = 0
        st_top = 0
        for i in range(1,n):
            if A[st[st_top]] > A[i]: # pop してから push
                while st_top >= 1 and A[st[st_top-1]] > A[i]:
                    st_top -= 1
                # st_top > 0 なら A[st[top-1]] <= A[i] < A[st[top]]
                # st[st_top] を左の子、st[st_top-1] を親にする
                self.left[i] = st[st_top]
                self.parent[self.left[i]] = i
                if st_top == 0:
                    self.root = i
                else:
                    self.parent[i] = st[st_top-1]
                    self.right[self.parent[i]] = i
                st[st_top] = i
            else: # push するだけ
                self.parent[i] = st[st_top]
                self.right[self.parent[i]] = i
                st_top += 1
                st[st_top] = i
import pypyjit
pypyjit.set_param('max_unroll_recursion=-1')
sys.setrecursionlimit(10**7)
N = ii()
A = li()
A = [-a for a in A]
ct = CartesianTree(A)
def dp(v):
    res = 0
    if ct.left[v] != -1:
        res = max(res, dp(ct.left[v]) + abs(v - ct.left[v]))
    if ct.right[v] != -1:
        res = max(res, dp(ct.right[v]) + abs(v - ct.right[v]))
    return res
print(dp(A.index(min(A))))