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
N,L,R = ms()
S = input()
T = [[] for _ in range(26)]
base = ord("a")
for i in range(N):
    T[ord(S[i])-base].append(i)
ans = 0
for i in range(N):
    l = min(N,i+L)
    r = min(N,i+R)
    #print(bisect_right(T[ord(S[i])-base], r) - bisect_left(T[ord(S[i])-base], l))
    ans += bisect_right(T[ord(S[i])-base], r) - bisect_left(T[ord(S[i])-base], l)
print(ans)