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
def ternary_search_int(f, left, right, eps, maximize=False):
    """
    f: int -> 値 を返す一峰性関数（山 or 谷）
    [left, right] の整数範囲で、f の最大値 or 最小値を探す。
    maximize=True  なら最大値を探す
    maximize=False なら最小値を探す
    戻り値: (arg_opt, f(arg_opt))
    """
    while right - left > eps:
        m1 = (2 * left + right) // 3
        m2 = (left + 2 * right) // 3
        f1 = f(m1)
        f2 = f(m2)
        if maximize:
            if f1 < f2:
                left = m1
            else:
                right = m2
        else:
            if f1 > f2:
                left = m1
            else:
                right = m2
    # 残った [left, right] を愚直に見る
    best_x = left
    best_val = f(left)
    for x in range(left + 1, right + 1):
        val = f(x)
        if (maximize and val > best_val) or (not maximize and val < best_val):
            best_val = val
            best_x = x
    return best_x, best_val
A,B = ms()
def f(x):
  return A/(pow((x+1),0.5)) + B*x
l = 0
r = pow(10,18)
_,ans = ternary_search_int(f,l,r,1000)
print(ans)