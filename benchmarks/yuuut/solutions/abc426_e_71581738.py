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
        tx,ty = tsx + dtx * t / tdist, tsy + dty * t / tdist
        ax,ay = asx + atx * t / adist, asy + aty * t / adist
        dist = math.sqrt((tx - ax)**2 + (ty - ay)**2)
        return dist
    while r-l>0.00000001:
        m1 = (l*2+r)/3
        m2 = (l+r*2)/3
        if f(m1)>f(m2): l = m1
        else: r = m2
    ans = min(f(l),f(r))
    def f(t):
        tx,ty = tsx + dtx * t / tdist, tsy + dty * t / tdist
        ax,ay = agx,agy
        dist = math.sqrt((tx - ax)**2 + (ty - ay)**2)
        return dist
    l = goal_time
    r = tdist
    while r-l>0.00000001:
        m1 = (l*2+r)/3
        m2 = (l+r*2)/3
        if f(m1)>f(m2): l = m1
        else: r = m2
    ans = min(ans,min(f(l),f(r)))
    print(ans)

for _ in range(ii()): solve()