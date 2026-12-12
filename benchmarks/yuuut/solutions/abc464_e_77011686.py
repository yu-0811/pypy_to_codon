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
H,W,Q = ms()
ans = [[-1]*W for _ in range(H)]
query = []
for _ in range(Q):
    r,c,x = input().split()
    query.append((int(r),int(c),x))
query = query[::-1]
for r,c,X in query:
    if ans[r-1][c-1] != -1: continue
    que = deque()
    que.append((r-1,c-1))
    ans[r-1][c-1] = X
    while que:
        x,y = que.popleft()
        for dx,dy in [(-1,0),(0,-1)]:
            nx,ny = x+dx,y+dy
            if 0<=nx and 0<=ny and ans[nx][ny] == -1:
                ans[nx][ny] = X
                que.append((nx,ny))
for i in range(H):
    for j in range(W):
        if ans[i][j] == -1: ans[i][j] = 'A'
    print("".join(ans[i]))