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
N,W = ms()
AB = [li() for _ in range(N)]
ans = 0
for pro in product((0,1),repeat=N):
    tmp = 0
    w = 0
    for i in range(N):
        if pro[i]:
            tmp += AB[i][0]
            w += AB[i][1]
    if w <= W:
        ans = max(ans,tmp)
print(ans)