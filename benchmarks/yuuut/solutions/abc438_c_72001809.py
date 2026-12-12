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
A = li()
tmp = [[inf,0]]
for a in A:
    if tmp[-1][0] == a:
        if tmp[-1][1] == 3:
            tmp.pop()
        else:
            tmp[-1][1] += 1
    else:
        tmp.append([a,1])
ans = 0
for i in range(1,len(tmp)):
    ans += tmp[i][1]
print(ans)