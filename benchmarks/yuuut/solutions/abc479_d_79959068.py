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
N,Q = ms()
L = [inf]+li()
R = li()+[inf]
LQ,RQ = [],[]
for _ in range(Q):
    s,t = ms()
    s -= 1
    t -= 1
    if s < t:
        LQ.append((s,t,_))
    else:
        RQ.append((s,t,_))
ans = [0]*Q
LQ.sort()
mr = inf
idx = 0
for s,t,i in LQ:
    while idx <= s:
        mr = min(mr,R[idx])
        idx += 1
    ans[i] = min(R[s],L[s]+mr)
RQ.sort(key=lambda x: -x[0])
ml = inf
idx = N-1
for s,t,i in RQ:
    while idx >= s:
        ml = min(ml,L[idx])
        idx -= 1
    # print(s,t,i,ml)
    ans[i] = min(L[s],R[s]+ml)
print(*ans,sep="\n")