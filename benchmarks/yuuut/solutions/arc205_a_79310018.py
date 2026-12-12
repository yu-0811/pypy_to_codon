import sys,math;sys.setrecursionlimit(10**9)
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
class CrossAccumulate:
    def __init__(self, grid: list[list[int]]):
        self.H = len(grid)
        self.W = len(grid[0])
        self.s = [[0] * (self.W + 1) for _ in range(self.H + 1)]
        for i in range(self.H):
            for j in range(self.W):
                self.s[i + 1][j + 1] = (
                    self.s[i][j + 1] + self.s[i + 1][j] - self.s[i][j] + grid[i][j]
                )
    def query(self, r1: int, c1: int, r2: int, c2: int) -> int:
        """
        左上(r1,c1), 右下(r2,c2) の閉区間矩形の和を返す
        """
        assert 0 <= r1 <= r2 < self.H and 0 <= c1 <= c2 < self.W
        return (
            self.s[r2 + 1][c2 + 1]
            - self.s[r1][c2 + 1]
            - self.s[r2 + 1][c1]
            + self.s[r1][c1]
        )
N,Q = ms()
S = [input() for _ in range(N)]
T = [[0]*N for _ in range(N)]
for i in range(N-1):
    for j in range(N-1):
        if S[i][j] == S[i+1][j] == S[i][j+1] == S[i+1][j+1] == ".":
            T[i][j] = 1
acc = CrossAccumulate(T)
for _ in range(Q):
    u,d,l,r = ms()
    u -= 1; d -= 1; l -= 1; r -= 1
    ans = acc.query(u,l,d-1,r-1)
    print(ans)