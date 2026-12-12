# library: https://github.com/yu-0811/competitive-programming-library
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
N = ii()
S = input()
L = -inf
T = set()
for i in range(N):
    T.add(S[i])
    if len(T) == 3:
        L = i
        break
if L == -inf: exit(print(0))
R = inf
T = set()
for i in reversed(range(N)):
    T.add(S[i])
    if len(T) == 3:
        R = i
        break
if R == inf: exit(print(0))
tmp = set()
cnt = [0]*3
ans = 0
r = L+1
for i in range(L+1,R):
    r = max(r,i)
    while r < R and len(tmp) < 3:
        tmp.add(S[r])
        cnt[ord(S[r])-ord("A")] += 1
        r += 1
    if len(tmp) == 3:
        ans += max(0,R-r+1)

    idx = ord(S[i])-ord("A")
    cnt[idx] -= 1
    if cnt[idx] == 0:
        tmp.discard(S[i])
print(ans)