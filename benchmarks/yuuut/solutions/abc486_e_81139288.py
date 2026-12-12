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
"""
wより小さい末尾で最大の長ささえわかればよい、各頂点につき
wの昇順に見れば全部小さいから最大だけでいい
"""
def solve():
    N,M = ms()
    W = defaultdict(list)
    for i in range(M):
        u,v,w = ms()
        W[w].append((u,v))
    K = list(W.keys())
    K.sort()
    L = [0]*N
    for w in K:
        tmp = []
        for u,v in W[w]:
            u -= 1
            v -= 1
            nu = max(L[u],L[v]+w)
            nv = max(L[v], L[u]+w)
            tmp.append((u,nu))
            tmp.append((v,nv))
        for u,nx in tmp:
            L[u] = max(L[u],nx)
    print(max(L))
for i in range(ii()):solve()