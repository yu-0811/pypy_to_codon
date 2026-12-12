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
A = [li() for i in range(N)]
dist = [[[inf,inf] for i in range(N)]for i in range(N)]
dist[0][0][1] = 1
que = deque([(0,0,1)])
while que:
    i,j,k = que.popleft()
    nk = 1-k
    for di,dj in [(0,1),(1,0),(-1,0),(0,-1)]:
        ni,nj = di+i,dj+j
        if 0<=ni<N and 0<=nj<N:
            if nk%2==0:
                if A[ni][nj] < A[i][j] and dist[ni][nj][nk] > dist[i][j][k]+1:
                    dist[ni][nj][nk] = dist[i][j][k]+1
                    que.append((ni,nj,nk))
            else:
                if A[ni][nj] > A[i][j] and dist[ni][nj][nk] > dist[i][j][k]+1:
                    dist[ni][nj][nk] = dist[i][j][k]+1
                    que.append((ni,nj,nk))
ans = min(dist[N-1][N-1])
print(ans if ans < inf else -1)