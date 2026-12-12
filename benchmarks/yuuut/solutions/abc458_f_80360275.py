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
def vec_mul(v: list[int], M: list[list[int]], mod: int):
    n = len(v)
    assert n == len(M)
    res = [0] * n
    for i in range(n):
        x, row = v[i], M[i]
        for j in range(n):
            res[j] = (res[j] + x * row[j]) % mod
    return res
# 行列 A と 行列 B の積を返す
def mat_mul(A: list[list[int]], B: list[list[int]], mod):
    assert len(A[0]) == len(B)
    K = len(B)
    end = K & -8
    BT = list(zip(*B))
    res = []
    for row in A:
        out = []
        for col in BT:
            total = 0
            # 多倍長整数の成長を抑えるため、8項ごとに剰余を取る
            for k in range(0, end, 8):
                total = (
                    total
                    + row[k] * col[k]
                    + row[k + 1] * col[k + 1]
                    + row[k + 2] * col[k + 2]
                    + row[k + 3] * col[k + 3]
                    + row[k + 4] * col[k + 4]
                    + row[k + 5] * col[k + 5]
                    + row[k + 6] * col[k + 6]
                    + row[k + 7] * col[k + 7]
                ) % mod
            for k in range(end, K):
                total += row[k] * col[k]
            out.append(total % mod)
        res.append(out)
    return res
# 行列累乗 M^K
def mat_pow(M: list[list[int]], K: int, mod: int):
    res = []
    while K > 0:
        if K & 1:
            if not res:
                # 最初の単位行列との積は、剰余を取ったコピーで置き換える
                res = [[x % mod for x in row] for row in M]
            else:
                res = mat_mul(M, res, mod)
        K >>= 1
        if K:
            M = mat_mul(M, M, mod)
    if not res:
        res = [[0] * len(M) for _ in range(len(M))]
        for i in range(len(M)):
            res[i][i] = 1
    return res
# dp[i] = 禁止文字を含まず末尾T_iになる通り
# M_{i,j} = T_i->T_jになる通り、ただし禁止文字列には遷移を許さない
N,K = ms()
S = [input() for _ in range(K)]
S = set(S)
T = set()
for s in S:
    for i in range(1, len(s)):
        T.add(s[:i])
T = list(T) + [""]
T.sort(key=lambda s: -len(s))
M = [[0]*len(T) for _ in range(len(T))]
for i in range(len(T)):
    cnt = 0
    for k in range(26):
        nex = T[i]+chr(ord('a')+k)
        if any(s in nex for s in S):
            cnt += 1
            continue
        for j in range(len(T)):
            if nex.endswith(T[j]):
                M[i][j] += 1
                cnt += 1
                break
dp = [0]*len(T)
dp[-1] = 1
dp = vec_mul(dp,mat_pow(M,N,mod),mod)
print(sum(dp) % mod)