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
class TupleHeap:
    def __init__(s, k=1, values=()):
        s.k = k
        s.q = list(values)
        s.keys = [x[0] if k == 1 else x[:k] for x in s.q]
        for i in range(len(s.q) // 2 - 1, -1, -1):
            s._down(i)
    def __len__(s):
        return len(s.q)
    def top(s):
        return s.q[0]
    def push(s, x):
        a, q = s.keys, s.q
        key = x[0] if s.k == 1 else x[:s.k]
        i = len(q)
        a.append(key)
        q.append(x)
        while i:
            p = (i - 1) // 2
            if not key < a[p]:
                break
            a[i], q[i] = a[p], q[p]
            i = p
        a[i], q[i] = key, x
    def _down(s, i):
        a, q = s.keys, s.q
        n = len(q)
        key, x = a[i], q[i]
        while 2 * i + 1 < n:
            j = 2 * i + 1
            if j + 1 < n and a[j + 1] < a[j]:
                j += 1
            if not a[j] < key:
                break
            a[i], q[i] = a[j], q[j]
            i = j
        a[i], q[i] = key, x
    def pop(s):
        a, q = s.keys, s.q
        result = q[0]
        key, x = a.pop(), q.pop()
        if q:
            a[0], q[0] = key, x
            s._down(0)
        return result
N,M = ms()
dist = [defaultdict(lambda: inf) for i in range(N+1)]
G = [set() for i in range(N+1)]
for i in range(M):
    u,v,c = ms()
    G[u].add((v,c))
cnt = [0]*(N+1)
hp = TupleHeap(1,[(0,1,0)])
vis = [inf]*(N+1)
while hp:
    cost,v,c = hp.pop()
    tmp = []
    for v2,c2 in G[v]:
        if c == c2: continue
        if dist[v2][c2] > cost+1:
            dist[v2][c2] = cost+1
            hp.push((cost+1,v2,c2))
            tmp.append((v2,c2))
    for v2,c2 in tmp:
        G[v].discard((v2,c2))
print(min(dist[N].values()) if dist[N].values() and min(dist[N].values()) < inf else -1)