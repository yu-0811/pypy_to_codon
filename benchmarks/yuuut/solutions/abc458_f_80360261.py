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
        for j in range(n):
            res[j] += v[i] * M[i][j]
            res[j] %= mod
    return res
# 行列 A と 行列 B の積を返す
# mod がいらない時は消して
def mat_mul(A: list[list[int]], B: list[list[int]], mod):
    assert len(A[0]) == len(B)
    K = len(B)
    BT = list(zip(*B))
    res = []
    for row in A:
        out = []
        for col in BT:
            total = 0
            # 多倍長整数の成長を抑えるため、8項ごとに剰余を取る
            for start in range(0, K, 8):
                for k in range(start, min(start + 8, K)):
                    total += row[k] * col[k]
                total %= mod
            out.append(total)
        res.append(out)
    return res
# 行列累乗
# 行列 M^K
# ダブリングみたいにする(繰り返し二乗法)
def mat_pow(M: list[list[int]], K: int, mod: int):
    res = [[0] * len(M) for _ in range(len(M))]
    # 単位行列で初期化する
    for i in range(len(M)):
        res[i][i] = 1
    while K > 0:
        if K & 1 == 1:
            res = mat_mul(M, res, mod)
        M = mat_mul(M, M, mod)
        K >>= 1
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