import sys,math;sys.setrecursionlimit(10**9)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
#from more_itertools import distinct_permutations,distinct_combinations
readline = sys.stdin.buffer.readline
def input():return sys.stdin.readline().rstrip()
def ii(): return int(input())
def ms(): return map(int, input().split())
def li(): return list(map(int,input().split()))
inf = pow(10,18)
mod = 998244353
#//////////////////////////
N = ii()
if N==1:
    print(1)
    exit()
P = li()
rem = [P[0]]
y = P[0]
for i in range(1,N):
    if y < P[i]:
        rem.append(P[i])
        y = P[i]
ans = len(rem)
PP = []
rem = set(rem)
for i in range(N):
    if not P[i] in rem:
        PP.append(P[i])
dp = [inf]*(N+1)
dp[0] = 0
for i in range(len(PP)):
    km1 = bisect_left(dp,PP[i])-1
    if dp[km1+1] > PP[i]:
        dp[km1+1] = PP[i]
for i in reversed(range(N+1)):
    if dp[i] != inf:
        ans += i
        break
print(ans)