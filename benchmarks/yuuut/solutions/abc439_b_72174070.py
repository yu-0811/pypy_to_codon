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
N = ii()
S = set()
while True:
    tmp = 0
    ns = str(N)
    for i in range(len(ns)):
        t = int(ns[i])
        t *= t
        tmp += t
    if tmp == 1: exit(print('Yes'))
    if tmp in S: break
    S.add(tmp)
    N = tmp
print('No')