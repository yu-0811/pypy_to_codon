# oj t -c "python3 main.py"
import sys,math; sys.setrecursionlimit(10**7)
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
#from more_itertools import distinct_permutations,distinct_combinations
#from sortedcontainers import SortedList,SortedSet
def input():return sys.stdin.readline().rstrip()
def ii():return int(input())
def ms():return map(int, input().split())
def li():return list(map(int,input().split()))
inf = pow(10,18); mod = 998244353
N = ii()
XY = [li() for _ in range(N)]
vec = defaultdict(int)
tyuten = defaultdict(int)
def normalize_vector(x1,y1,x2,y2):
    dx = x1 - x2
    dy = y1 - y2
    if dx == 0:
        dx = 0; dy = 1
    elif dy == 0:
        dx = 1; dy = 0
    else:
        if dx < 0:
            dx *= -1
            dy *= -1
        g = math.gcd(abs(dx),abs(dy))
        dx //= g
        dy //= g
    return (dx,dy)
for i in range(N):
    for j in range(i+1,N):
        vec[normalize_vector(XY[i][0],XY[i][1],XY[j][0],XY[j][1])] += 1
        tyuten[(XY[i][0] + XY[j][0], XY[i][1] + XY[j][1])] += 1
ans = 0
for v in vec.values():
    ans += v * (v-1) // 2
for v in tyuten.values():
    ans -= v * (v-1) // 2
print(ans)