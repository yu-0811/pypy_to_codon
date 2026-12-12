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
#//////////////////////////
def run_length_compression(S: str):
    res = []
    tmp = S[0]
    cnt = 1
    for i in range(1, len(S)):
        if S[i] == tmp:
            cnt += 1
        else:
            res.append((tmp, cnt))
            tmp = S[i]
            cnt = 1
    res.append((tmp, cnt))
    return res
N = ii()
ST = []
for i in range(N):
    s,t = ms()
    ST.append((s,t,i))
ST.sort()
tmp = []
for i in range(N-1):
    if ST[i][1] > ST[i+1][1]:
        exit(print('No'))
idx = []
for s,t,i in ST:
    if s > t:
        tmp.append(-1)
    else:
        tmp.append(1)
    idx.append(i+1)
tmp = run_length_compression(tmp)
ans = []
i = 0
for t,c in tmp:
    if t == -1:
        for j in range(i,i+c):
            ans.append(idx[j])
    else:
        for j in reversed(range(i,i+c)):
            ans.append(idx[j])
    i += c
print('Yes')
print(*ans)