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
class SparseTable:
    def __init__(s, arr, op):
        """
        arr: 配列
        op: 演算 (結合則、冪等則を満たすこと)
        時間計算量: O(n log n) 構築, O(1) クエリ
        """
        s.op = op
        s.n = n = len(arr)
        # table[k][i] = i から長さ 2^k の区間に対する演算結果
        s.tab = tab = [arr[:]]
        for k in range(n.bit_length() - 1):
            prev = tab[-1]
            row = prev[1 << k :]
            for i in range(len(row)):
                row[i] = op(prev[i], row[i])
            tab.append(row)
    def query(s, l, r):
        assert 0 <= l < r <= s.n
        # 2^k <= r - l を満たす最大の k を求める
        k = (r - l).bit_length() - 1
        # [l, l + 2^k) と [r - 2^k, r) の区間に分割して計算
        return s.op(s.tab[k][l], s.tab[k][r - (1 << k)])
N,K = ms()
A = li()
front = [False]*N
mx = [0]*N
prev = A[0]
mx[0] = A[0]
front[0] = True
for i in range(1,N):
    if prev > A[i]:
        break
    prev = A[i]
    mx[i] = max(mx[i-1],A[i])
    front[i] = True
back = [False]*N
prev = A[-1]
back[-1]= True
mi = [inf]*N
mi[-1] = A[-1]
for i in reversed(range(N-1)):
    if prev < A[i]:
        break
    prev = A[i]
    mi[i] = min(mi[i-1],A[i])
    back[i] = True
stmi = SparseTable(A,min)
stmx = SparseTable(A,max)
for i in range(N-K):
    if i > 0 and front[i-1] == False:
        continue
    if i+K < N and back[i+K] == False:
        continue
    l = mx[i-1] if i > 0 else 0
    r = mi[i+K] if i+K < N else inf
    if l <= stmi.query(i,i+K) and stmx.query(i,i+K) <= r:
        exit(print("Yes"))
print("No")