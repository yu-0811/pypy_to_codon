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
N,Q = ms()
A = li()
A.sort()
ANS = []
for _ in range(Q):
    x,y = ms()
    ng,ok = x-1,2*pow(10,9)+1
    lx = bisect_left(A,x)
    def judge(mid):
        mx = bisect_right(A,mid)
        return mid - (x-1) - (mx - lx) >= y

    while abs(ok-ng)>1:
        mid = (ok+ng)//2
        if judge(mid): # 条件を満たすなら
            ok = mid
        else:
            ng = mid
    ANS.append(ok)
print(*ANS,sep="\n")