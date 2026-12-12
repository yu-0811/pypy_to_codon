# oj t -c "python3 main.py"
import sys,math;sys.setrecursionlimit(10**9)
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
N,K = ms()
A = li()
B = [0]+list(accumulate(A))
# 切り上げ除算
def ceilDiv(p: int, q: int) -> int:
    return (p + q - 1) // q
def judge(mid):
    tmp = 0
    for i in range(N):
      tmp += ceilDiv(max(0,mid-A[i]),i+1)
    return tmp <= K
def megru_bisect(ng,ok):
  while abs(ok-ng)>1:
    mid = (ok+ng)//2
    if judge(mid): # 条件を満たすなら
      ok = mid
    else:
      ng = mid
  return ng,ok
print(megru_bisect(3*inf,0)[1])