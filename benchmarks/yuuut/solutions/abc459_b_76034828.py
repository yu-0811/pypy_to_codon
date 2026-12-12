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
N  = ii()
S = input().split()
ans = 0
for s in S:
    ans *= 10
    if s[0] <= 'r': ans += (ord(s[0]) - ord('a'))//3 + 2
    elif s[0] == 's': ans += 7
    elif s[0] in ['t','u','v']: ans += 8
    else: ans += 9
print(ans)