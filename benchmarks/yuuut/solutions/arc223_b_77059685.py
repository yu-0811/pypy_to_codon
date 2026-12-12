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
def run_length_compression(S : str):
    res = []
    tmp = S[0]
    cnt = 1
    for i in range(1,len(S)):
        if S[i]==tmp: cnt += 1
        else:
            res.append((tmp,cnt))
            tmp = S[i]; cnt = 1
    res.append((tmp,cnt))
    return res
P = [1]
for i in range(1,2*pow(10,5)+1):
    P.append((P[-1]*i)%mod)
"""
1 通り
1 5 3 6 2 4
1 3 5 6 2 4
3 1 5 6 2 4
3 1 5 2 6 4
1 5 3 2 6 4
1 3 5 2 6 4
2 6 10
2 10 6
6 2 10
6 10 2
10 6 2
10 2 6
↓これたぶん9
6 5
2 2 3 1 1 4
4 6
1 1 4 4
1 4 1 4
4 1 1 4
4 1 4 1
1 4 4 1
4 1 4 1
1 1 1 4 4
1 1 4 1 4
1 4 1 1 4
4 1 1 1 4
4 1 1 4 1
4 1 4 1 1
4 4 1 1 1
1 1 4 4 1
1 4 1 4 1
1 4 4 1 1
120 / 6*2 = 10
1 4 1
4 1 1
1 1 4
"""
def ExpectedValueMod(P,Q,mod): # P/Q mod m
  denominator = pow(Q,-1,mod)
  return P*denominator%mod
def solve():
    N,K = ms()
    A = li()
    AK = [a%K for a in A]
    rlc = run_length_compression(AK)
    ans = 1
    tmp = 0
    prev = 0
    i = 0
    j = 0
    while i < len(rlc):
        s,cnt = rlc[i]
        if s == 0 or (K%2 == 0 and s == K//2):
            C = defaultdict(int)
            for k in range(j, j+cnt):
                C[A[k]] += 1
            ways = P[cnt]
            for v in C.values():
                ways *= pow(P[v], -1, mod)
                ways %= mod
            ans *= ways
            ans %= mod
            j += cnt
        else:
            cnt1,cnt2 = rlc[i][1],0
            f = 1
            t = (K-s)%K
            while i+1 < len(rlc) and rlc[i+1][0] == t:
                if f: cnt2 += rlc[i+1][1]
                else: cnt1 += rlc[i+1][1]
                t = (K-t)%K
                i += 1
                f ^= 1
            ans *= ExpectedValueMod(P[cnt1+cnt2],(P[cnt1]*P[cnt2])%mod,mod)
            ans %= mod
            j += cnt1 + cnt2
        i += 1
    print(ans)
for _ in range(ii()): solve()