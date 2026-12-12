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
N,S,L = ms()
A = li()
S -= 1
B = A[S:]
acc = [0] + list(accumulate(B))
C = A[:S][::-1]
acc2 = [0] + list(accumulate(C))
ans = 1
for i in range(S+1):
    tmp = acc2[i]*2
    if tmp > L: continue
    t2 = bisect_right(acc,L-tmp)
    # print(i,tmp,t2)
    ans = max(i+t2,ans)
# print(acc2)
for i in range(N-S):
    if len(acc) == i: break
    tmp = acc[i]*2
    if tmp > L: continue
    t2 = bisect_right(acc2,L-tmp)
    # print(i,acc[i],tmp,t2)
    ans = max(i+t2,ans)
print(ans)