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
def solve():
    S = input()
    H = []
    cnt = defaultdict(int)
    for s in S: cnt[s] += 1
    for k,v in cnt.items():
        heappush(H,(-v,k))
    ans = []
    prev = (-inf,"")
    while H:
        v,k = heappop(H)
        ans.append(k)
        if prev != (-inf,""):
            heappush(H,prev)
        if v+1 < 0:
            prev = (v+1,k)
        else:
            prev = (-inf,"")
    if prev != (-inf,""):
        print('No')
        return
    print('Yes')
    print(''.join(ans))
for _ in range(ii()): solve()