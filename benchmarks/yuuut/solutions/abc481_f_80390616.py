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
class PackedTupleHeap:
    def __init__(s, arity=2, bits=20, values=()):
        s.bits = (bits,) * (arity - 1) if isinstance(bits, int) else tuple(bits)
        s.q = [s._pack(x) for x in values]
        heapify(s.q)
    def __len__(s):
        return len(s.q)
    def _pack(s, x):
        x = tuple(x)
        v = x[0]
        for a, b in zip(x[1:], s.bits):
            v = (v << b) | a
        return v
    def _unpack(s, v):
        x = []
        for b in reversed(s.bits):
            x.append(v & ((1 << b) - 1))
            v >>= b
        return (v, *reversed(x))
    def top(s):
        return s._unpack(s.q[0])
    def push(s, x):
        heappush(s.q, s._pack(x))
    def pop(s):
        return s._unpack(heappop(s.q))
#//////////////////////////
N,M = ms()
G = [[] for _ in range(N+1)]
min_c = max_c = 0
for _ in range(M):
    a,b,c = ms()
    G[a].append((b,c))
    min_c = min(min_c,c)
    max_c = max(max_c,c)
dist = [inf]*(N+1)
dist[0] = 0
# c は min_c を引いて非負にして格納し、pop 後に戻す。
hq = PackedTupleHeap(4, bits=((max_c-min_c).bit_length(), N.bit_length(), N.bit_length()))
prev = [(inf,inf)]*(N+1)
hq.push((0,-min_c,1,0))
R = -1
vis = set()
while hq:
    r,c,v,pv = hq.pop()
    c += min_c
    if dist[v] != inf: continue
    prev[v] = (pv,c)
    if (r,c) not in vis:
        R += 1
        vis.add((r,c))
    dist[v] = (dist[pv]*10 + c) % mod
    for v2,c2 in G[v]:
        if dist[v2] != inf: continue
        hq.push((R,c2-min_c,v2,v))
print("\n".join(map(str,dist[2:])))