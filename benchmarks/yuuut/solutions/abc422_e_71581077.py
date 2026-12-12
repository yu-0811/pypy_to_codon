# oj t -c "python3 main.py"
import sys,math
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
#/////////////////////////////////
import time,random
start = time.time()
N = ii()
XY = [li() for _ in range(N)]
# (x0,y0) - (x1,y1) を通る直線の上に (px,py) があるか
def on_line(x0,y0,x1,y1,px,py) -> bool:
    return (y1 - y0) * (px - x0) == (x1 - x0) * (py - y0)
# 2点 (x0, y0), (x1, y1) を通る直線 ax + by + c = 0 の (a, b, c) を返す
def get_line_abc(x0, y0, x1, y1):
    a = y1 - y0
    b = x0 - x1
    c = -(a * x0 + b * y0)
    return a, b, c
while time.time() - start < 1.7:
    i = random.randrange(N-1)
    j = random.randrange(i+1,N)
    cnt = 0
    x0,y0 = XY[i]
    x1,y1 = XY[j]
    for k in range(N):
        px,py = XY[k]
        if on_line(x0,y0,x1,y1,px,py):
            cnt += 1
    if cnt >= (N+1)//2:
        a, b, c = get_line_abc(x0, y0, x1, y1)
        print("Yes")
        print(a, b, c)
        exit()
print('No')