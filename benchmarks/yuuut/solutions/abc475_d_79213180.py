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
from collections import defaultdict
"""
高速素因数分解 https://atcoder.jp/contests/abc177/editorial/82
素因数分解をしたい最大の数を N として
構築 O(N log log N)
素因数分解 O(log N)
init_factorization の引数に最大の数 N を入れて初期化
"""
def init_factorization(N: int) -> list[int]:
    # N 以下の整数に対して最小の素因数を求める
    # D[i] = i の最小の素因数
    D = [1] * (N + 1)
    for i in range(2, N + 1):
        if D[i] != 1:
            continue
        for j in range(i, N + 1, i):
            if D[j] == 1:
                D[j] = i
    return D
# D = init_factorization()
# 素因数分解
def factorization(x: int) -> dict[int, int]:
    res = defaultdict(int)
    while x != 1:
        res[D[x]] += 1
        x //= D[x]
    return res
# エラトステネスの篩
# O (N log log N)
def eratosthenes(N: int):
    prime_number = list()  # 素数
    isprime = [True] * (N + 1)  # isprime[i]==True なら i は素数
    isprime[0], isprime[1] = False, False
    for p in range(2, N + 1):
        if not isprime[p]:
            continue
        q = p * 2
        while q <= N:
            isprime[q] = False
            q += p
    for p in range(2, N + 1):
        if isprime[p]:
            prime_number.append(p)
    return prime_number, isprime
# M 以下の素数リストを返す
# O(M log log M)
def res_primeList(M):
    isprime = [True] * (M + 1)
    isprime[0], isprime[1] = False, False
    for i in range(2, M + 1):
        if i * i > M:
            break
        if isprime[i]:
            for j in range(i * i, M + 1, i):
                isprime[j] = False
    return [i for i in range(2, M + 1) if isprime[i]]
S = input()
for p in res_primeList(10**(len(S))):
    t = str(p)
    if len(t) != len(S): continue
    ok = True
    for i in range(len(S)):
        for j in range(i+1,len(S)):
            if (S[i] == S[j]) != (t[i] == t[j]):
                ok = False
    if ok:
        exit(print(p))

print(-1)