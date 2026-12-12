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
S = input()
A = [0]*N
B = [0]*N
C = [0]*N
for i in range(N):
    if S[i]=="A": A[i]+=1
    elif S[i]=="B": B[i]+=1
    else: C[i]+=1
A = list(accumulate(A))
B = list(accumulate(B))
C = list(accumulate(C))
cntAB = 0
cnt = defaultdict(int)
cnt[0] += 1
for i in range(N):
    cntAB += cnt[A[i]-B[i]]
    cnt[A[i]-B[i]] += 1
cntBC = 0
cnt = defaultdict(int)
cnt[0] += 1
for i in range(N):
    cntBC += cnt[B[i]-C[i]]
    cnt[B[i]-C[i]]+=1
cntAC = 0
cnt = defaultdict(int)
cnt[0] += 1
for i in range(N):
    cntAC += cnt[A[i]-C[i]]
    cnt[A[i]-C[i]] += 1

cntABC = 0
cnt = defaultdict(int)
cnt[(0,0)]+=1
for i in range(N):
    cntABC += cnt[(A[i]-B[i],B[i]-C[i])]
    cnt[(A[i]-B[i],B[i]-C[i])] += 1
print(N*(N+1)//2 - cntAB - cntAC - cntBC + 2*cntABC)