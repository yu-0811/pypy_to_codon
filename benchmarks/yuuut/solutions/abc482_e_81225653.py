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
"""
木の直径が偶数のときは中心から距離dで同じ色をかけたらいいだけ
奇数なら2つ割ってうまいことやる
"""
N = ii()
G = [[] for i in range(N)]
for i in range(N-1):
    u,v = ms()
    u -= 1
    v -= 1
    G[v].append(u)
    G[u].append(v)
C = li()
def bfs(s):
    que = deque([s])
    dist = [inf]*N
    dist[s] = 0
    prev = [-1]*N
    while que:
        v = que.popleft()
        for v2 in G[v]:
            if dist[v2] > dist[v]+1:
                dist[v2] = dist[v]+1
                que.append(v2)
                prev[v2] = v
    return dist, prev
d,_ = bfs(0)
a = d.index(max(d))
dist,prev = bfs(a)
b = dist.index(max(dist))
d = max(dist)
if d%2==0:
    R = b
    for _ in range(d//2):
        R = prev[R]
    d2 = d//2
    Sum = [0]*(N+1)
    Sum2 = [0]*(N+1)
    dist = [inf]*N
    tmp = [0]*(N+1)
    for s in G[R]:
        que = deque([s])
        dist[s] = 0
        S = set()
        while que:
            v = que.popleft()
            if dist[v]+1 == d2:
                tmp[C[v]] += 1
                S.add(C[v])

            for v2 in G[v]:
                if v2 == R: continue
                if dist[v2] > dist[v]+1:
                    dist[v2] = dist[v]+1
                    que.append(v2)
        for s in S:
            Sum[s] += tmp[s]
            Sum2[s] += tmp[s]*tmp[s]
            tmp[s] = 0
    ans = 0
    for i in range(1,N+1):
        ans += ((Sum[i])**2 - Sum2[i])//2
    print(ans)
else:
    R1 = b
    for _ in range(d//2):
        R1 = prev[R1]
    R2 = prev[R1]
    d2 = d//2
    def bfs2(s,ban):
        que = deque([s])
        dist = [inf]*N
        dist[s] = 0
        while que:
            v = que.popleft()
            for v2 in G[v]:
                if v2 == ban: continue
                if dist[v2] > dist[v]+1:
                    dist[v2] = dist[v]+1
                    que.append(v2)
        return dist

    dist1 = bfs2(R1,R2)
    dist2 = bfs2(R2,R1)
    cnt1 = [0]*(N+1)
    cnt2 = [0]*(N+1)
    for v in range(N):
        if dist1[v] == d2:
            cnt1[C[v]] += 1
        elif dist2[v] == d2:
            cnt2[C[v]] += 1
    ans = 0
    for i in range(1,N+1):
        ans += cnt1[i] * cnt2[i]
    print(ans)