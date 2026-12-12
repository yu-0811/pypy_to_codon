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
def solve():
    N,W = ms()
    X = [[] for _ in range(62)]
    for _ in range(N):
        x,y = ms()
        X[x].append(y)
    ans = 0
    for x in range(W.bit_length()):
        X[x].sort(reverse=True)
        if W % 2 and X[x]:
            ans += X[x][0]
            X[x].pop(0)
        for i in range(0,len(X[x]),2):
            tmp = X[x][i]
            if i+1 < len(X[x]):
                tmp += X[x][i+1]
            X[x+1].append(tmp)
        W >>= 1
    print(ans)
    # for b in range(1,W.bit_length()+1):
    #     tmp = []
    #     while XY and XY[0][0] == 0:
    #         tmp.append(heappop(XY)[1])
    #     nxy = []
    #     tmp.sort(reverse=True)
    #     if W % 2 and tmp:
    #         ans += tmp[0]
    #         tmp.pop(0)
    #     for i in range(0,len(tmp),2):
    #         y = tmp[i]
    #         if i+1 < len(tmp):
    #             y += tmp[i+1]
    #         nxy.append((0,y))
    #     while XY:
    #         x,y = heappop(XY)
    #         nxy.append((x-1,y))
    #     heapify(nxy)
    #     XY = nxy
    #     W >>= 1
for _ in range(ii()): solve()