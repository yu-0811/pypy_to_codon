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
class TupleHeap:
    def __init__(s, arity=2, values=()):
        s.d = [[] for _ in range(arity)]
        for x in values:
            for a, v in zip(s.d, x):
                a.append(v)
        for i in range(len(s) // 2 - 1, -1, -1):
            s._down(i)
    def __len__(s):
        return len(s.d[0])
    def top(s):
        return tuple(a[0] for a in s.d)
    def _lt(s, i, j):
        for a in s.d:
            if a[i] != a[j]:
                return a[i] < a[j]
        return False
    def _swap(s, i, j):
        for a in s.d:
            a[i], a[j] = a[j], a[i]
    def push(s, x):
        i = len(s)
        for a, v in zip(s.d, x):
            a.append(v)
        while i:
            p = (i - 1) // 2
            if not s._lt(i, p):
                break
            s._swap(i, p)
            i = p
    def _down(s, i):
        n = len(s)
        while 2 * i + 1 < n:
            j = 2 * i + 1
            if j + 1 < n and s._lt(j + 1, j):
                j += 1
            if not s._lt(j, i):
                break
            s._swap(i, j)
            i = j
    def pop(s):
        x = s.top()
        s._swap(0, len(s) - 1)
        for a in s.d:
            a.pop()
        s._down(0)
        return x
#//////////////////////////
N,M = ms()
G = [[] for _ in range(N+1)]
for _ in range(M):
    a,b,c = ms()
    G[a].append((b,c))
dist = [inf]*(N+1)
dist[0] = 0
hq = TupleHeap(4)
prev = [(inf,inf)]*(N+1)
hq.push((0,0,1,0))
R = -1
vis = set()
while hq:
    r,c,v,pv = hq.pop()
    if dist[v] != inf: continue
    prev[v] = (pv,c)
    if (r,c) not in vis:
        R += 1
        vis.add((r,c))
    dist[v] = (dist[pv]*10 + c) % mod
    for v2,c2 in G[v]:
        if dist[v2] != inf: continue
        hq.push((R,c2,v2,v))
print("\n".join(map(str,dist[2:])))