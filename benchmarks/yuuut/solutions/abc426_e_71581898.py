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
def pos_after_t(sx, sy, gx, gy, t, v, dist=None):
    """
    始点(sx, sy) → 終点(gx, gy) を速さ v で動くとき、
    t 秒後の位置を返す（到達したらゴールにとどまる）。
    dist = 始点と終点の距離（前計算しといた方が速い）
    """
    # (dx,dy) = 方向ベクトル
    dx = gx - sx
    dy = gy - sy
    if dist is None:
        dist = math.sqrt(dx * dx + dy * dy)
    # 始点と終点が同じ
    if dist == 0 or v <= 0:
        return sx, sy
    # 進んだ距離
    move = v * t
    # すでに（またはちょうど）到達している
    if move >= dist:
        return gx, gy
    # 全体の何割進んだか
    u = move / dist
    # 方向ベクトルに進んだ距離をかける
    x = sx + dx * u
    y = sy + dy * u
    return x, y
def ternary_search_float(f, left, right, eps=1e-9, maximize=False):
    """
    f が [left, right] 上で 凸 or 凹 だと仮定して、
    その最小値（または最大値）を 3 分探索で求める。
    maximize=False: 最小値を探す
    maximize=True : 最大値を探す
    返り値: (最適解の範囲の左端, 右端, f(中点))
    """
    while right - left > eps:
        m1 = (2 * left + right) / 3
        m2 = (left + 2 * right) / 3
        f1 = f(m1)
        f2 = f(m2)
        if not maximize:
            # 最小値探索
            if f1 > f2:
                left = m1
            else:
                right = m2
        else:
            # 最大値探索
            if f1 < f2:
                left = m1
            else:
                right = m2
        if right - left < eps:
            break
    x = (left + right) / 2
    return left, right, f(x)
def solve():
    tsx,tsy,tgx,tgy=ms()
    asx,asy,agx,agy=ms()
    if (tsx - tgx)**2 + (tsy - tgy)**2 < (asx - agx)**2 + (asy - agy)**2:
        # swap(t.a)
        tsx,tsy,tgx,tgy,asx,asy,agx,agy = asx,asy,agx,agy,tsx,tsy,tgx,tgy
    goal_time = math.sqrt((asx - agx)**2 + (asy - agy)**2)
    l = 0
    r = goal_time
    dtx,dty = tgx - tsx, tgy - tsy
    atx,aty = agx - asx, agy - asy
    tdist = math.hypot(dtx,dty)
    adist = math.hypot(atx,aty)
    def f(t):
        tx,ty = pos_after_t(tsx,tsy,tgx,tgy,t,1,tdist)
        ax,ay = pos_after_t(asx,asy,agx,agy,t,1,adist)
        dist = math.sqrt((tx - ax)**2 + (ty - ay)**2)
        return dist
    _,_,ans = ternary_search_float(f,0,goal_time,eps=0.00000001)
    def f(t):
        tx,ty = pos_after_t(tsx,tsy,tgx,tgy,t,1,tdist)
        ax,ay = agx,agy
        dist = math.sqrt((tx - ax)**2 + (ty - ay)**2)
        return dist
    l = goal_time
    r = tdist
    _,_,ans2 = ternary_search_float(f,l,r,eps=0.00000001)
    ans = min(ans,ans2)
    print(ans)

for _ in range(ii()): solve()