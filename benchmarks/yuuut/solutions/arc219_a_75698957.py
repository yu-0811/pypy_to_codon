# oj t -c "python3 main.py"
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
N,M = ms()
S = [input() for _ in range(N)]
S = set(S)
def dfs(t,S):
    if len(t) == M:
        if len(S) == 0: return t
        else: return ""
    for i in ["0","1"]:
        tmp = set()
        for s in S:
            if s[len(t)] == i:
                tmp.add(s)
        res = dfs(t+i,S-tmp)
        if res != "": return res
    return ""
res = dfs("",S)
if res == "": print('No')
else:
    print('Yes')
    print(res)