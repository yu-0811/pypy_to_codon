import sys,math;sys.setrecursionlimit(10**9)
import pypyjit
pypyjit.set_param('max_unroll_recursion=-1')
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
# 組合せ総数ライブラリ
# class Comb:
#   def __init__(self,n,mod):
#     self.mod = mod
#     self.n = n
#     self.fact = [1, 1]
#     self.factinv = [1, 1]
#     self.inv = [0, 1]
#     for i in range(2,self.n+1):
#         self.fact.append((self.fact[i-1] * i) % self.mod)
#         self.inv.append((self.mod-self.inv[self.mod % i] * (self.mod // i)) % self.mod)
#         self.factinv.append((self.factinv[i-1] * self.inv[i]) % self.mod)

#   def C(self,n,k): # nCk % modを返す
#     assert n <= self.n
#     if (k < 0 or n < 0) or (n < k):return 0
#     if k==1: return n
#     k = min(k,n-k)
#     return self.fact[n]*self.factinv[k]%self.mod*self.factinv[n-k]%self.mod
#   # 重複組合せ nHr % modを返す
#   def H(self,n,r):
#       return self.C(n+r-1,r)
k = 10**6+1
fact_inv = [0]*(k)
inv = [0]*k
fact_inv[0] = fact_inv[1] = 1
inv[1] = 1
for i in range(2,k):
    inv[i] = mod - inv[mod % i] * (mod // i) % mod
    fact_inv[i] = fact_inv[i - 1] * inv[i] % mod
def nCk(n,k):
    ans = 1
    i = n
    while i >= n-k+1:
        ans *= i
        ans %= mod
        i-=1
    return ans * fact_inv[k] % mod
N = ii()
P = [-1,-1]+li()
C = [-1]+li()
D = [-1]+li()
accC = [0]*(N+1)
accD = [0]*(N+1)
# comb = Comb(10**9+1,mod)
G = [[] for _ in range(N+1)]
for i in range(2,N+1):
    G[P[i]].append(i)
dp = [0]*(N+1)
def dfs(v):
    if len(G[v]) == 0:
        accC[v] = C[v]
        accD[v] = D[v]
        if D[v] > C[v]: return
        dp[v] = nCk(C[v],D[v])
        return
    res = 1
    for v2 in G[v]:
       dfs(v2)
       res *= dp[v2]
       res %= mod
       accC[v] += accC[v2]
       accD[v] += accD[v2]
    accC[v] += C[v]
    accC[v] %= mod
    # print(accC[v] - accD[v])
    # if accC[v] - accD[v] >= D[v]:
    dp[v] = res * nCk((accC[v] - accD[v]) % mod, D[v])
    dp[v] %= mod
    accD[v] += D[v]
    accD[v] %= mod
dfs(1)
print(dp[1])