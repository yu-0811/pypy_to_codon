# oj t -c "python3 main.py"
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
#/////////////////////////////////
from functools import cmp_to_key
def compare(a:tuple[int,int], b:tuple[int,int]):
    ax, ay = XY[a]
    bx, by = XY[b]

    # 領域判定 (0: 上半平面 [0, 180度), 1: 下半平面 [180, 360度))
    # ay < 0 または (ay == 0 かつ ax < 0) の場合が下半平面
    ah = 1 if (ay < 0 or (ay == 0 and ax < 0)) else 0
    bh = 1 if (by < 0 or (by == 0 and bx < 0)) else 0
    # 領域が異なる場合上半平面を優先
    if ah != bh:
        return -1 if ah < bh else 1

    # 外積計算 (ax*by - ay*bx)
    # 正なら反時計回り(aが先)、負なら時計回り(bが先)
    cross = ax * by - ay * bx
    if cross > 0: return -1
    if cross < 0: return 1
    return 0
def is_same_angle(p1, p2):
    """
    2点 p1, p2 が原点から見て同じ偏角（同じ方向）にあるか判定する。
    ※原点(0,0)が含まれる場合はFalse
    """
    ax, ay = XY[p1]
    bx, by = XY[p2]

    # 1. 外積が0でなければ、そもそも同一直線上にない
    if ax * by - ay * bx != 0:
        return False

    # 2. 内積が正でなければ、逆向き（180度反対）または原点を含んでいる
    #    内積 > 0 ならば同じ向き
    if ax * bx + ay * by > 0:
        return True

    return False
N,Q = ms()
XY = [tuple(ms()) for _ in range(N)]
ord = list(range(N))
ord.sort(key=cmp_to_key(compare))
ord.reverse()
# previdx_to_ordidx[i] = 入力順 i の点が ord 内で何番目か
previdx_to_ordidx = [0]*N
for i in range(N):
    previdx_to_ordidx[ord[i]] = i
L = [0]*N
prev = 0
for i in range(1,N):
    if is_same_angle(ord[i], ord[prev]):
        L[i] = prev
    else:
        L[i] = i
        prev = i
R = [N-1]*N
prev = N-1
for i in range(N-2,-1,-1):
    if is_same_angle(ord[i], ord[prev]):
        R[i] = prev
    else:
        R[i] = i
        prev = i
for _ in range(Q):
    a,b = ms()
    a -= 1; b -= 1
    aidx = previdx_to_ordidx[a]
    bidx = previdx_to_ordidx[b]
    la = L[aidx]
    rb = R[bidx]
    # print("!",la, rb)
    if la <= rb:
        print(rb - la + 1)
    else:
        print((N - la) + rb + 1)