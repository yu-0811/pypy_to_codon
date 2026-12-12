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
def solve():
    N,M = ms()
    G = [[] for _ in range(N+1)]
    E = []
    for _ in range(M):
        a,b = ms()
        E.append((a,b))
        G[a].append(b)
        G[b].append(a)

    dist = [inf]*(N+1)
    P = [-1]*(N+1)
    prev = [inf]*(N+1)
    j = 0
    for i in range(1,N+1):
        if dist[i]!=inf: continue
        que = deque()
        que.append(i)
        dist[i] = 0
        while que:
            v = que.popleft()
            for v2 in G[v]:
                if dist[v2] > dist[v]+1:
                    dist[v2] = dist[v]+1
                    P[v2] = j
                    prev[v2] = v
                    que.append(v2)
        j += 1

    for a,b in E:
        if P[a]==P[b] and dist[a] == dist[b]:
            p1 = []
            tmp = a
            while tmp != inf:
                p1.append(tmp)
                tmp = prev[tmp]
            p2 = []
            tmp = b
            while tmp != inf:
                p2.append(tmp)
                tmp = prev[tmp]
            # print(a,b,p1,p2)
            for j in reversed(range(len(p1))):
                if p1[-1] == p2[-1]:
                    if j>0 and p1[-2]==p2[-2]:
                        p1.pop()
                        p2.pop()
                    else:
                        p2.pop()
                        break
                else:
                    break
            p2 = p2[::-1]
            ans = p1+p2
            assert len(ans) == len(set(ans))
            assert len(ans)%2
            print(len(ans))
            print(*ans)
            return
    print(-1)
for _ in range(ii()): solve()