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
from warnings import warn
class segtree:  # すべて 0-index
    def __init__(s, v, op, e):
        s.n = len(v)
        s.op = op
        s.e = e
        s.z = 1 << (s.n - 1).bit_length()
        d = s.d = [e] * (2 * s.z)
        d[s.z : s.z + s.n] = v
        for i in range(s.z - 1, 0, -1):
            d[i] = op(d[2 * i], d[2 * i + 1])
    # 1 点更新
    def set(s, p, x):
        assert 0 <= p and p < s.n
        d, op = s.d, s.op
        p += s.z
        d[p] = x
        p >>= 1
        while p:
            d[p] = op(d[2 * p], d[2 * p + 1])
            p >>= 1
    # 元の配列の p 番目の要素を取得
    def get(s, p):
        assert 0 <= p and p < s.n
        return s.d[p + s.z]
    # [l,r) の演算結果を返す
    def prod(s, l, r):
        assert 0 <= l and l <= r and r <= s.n
        if l == r:
            warn("l=r in prod(l,r)")
            return s.e
        d, op = s.d, s.op
        sml = smr = s.e
        l += s.z
        r += s.z
        while l < r:
            if l & 1:
                sml = op(sml, d[l])
                l += 1
            if r & 1:
                smr = op(d[r - 1], smr)
            l >>= 1
            r >>= 1
        return op(sml, smr)

    # option: 1 点加算
    def add(s, p, x):
        assert 0 <= p and p < s.n
        d, op = s.d, s.op
        p += s.z
        d[p] += x
        p >>= 1
        while p:
            d[p] = op(d[2 * p], d[2 * p + 1])
            p >>= 1
    # option: 全区間の演算結果を返す
    def all_prod(s):
        return s.d[1]
    # option: check(operate(data[l],data[l+1],...,data[r-1])) = True
    # を満たす最大の r を返す
    def max_right(s, l, check):
        assert 0 <= l <= s.n
        assert check(s.e)
        if l == s.n:
            return s.n
        d, op, z = s.d, s.op, s.z
        l += z
        sm = s.e
        while True:
            while l % 2 == 0:
                l >>= 1
            nxt = op(sm, d[l])
            if not check(nxt):
                while l < z:
                    l *= 2
                    nxt = op(sm, d[l])
                    if check(nxt):
                        sm = nxt
                        l += 1
                return l - z
            sm = nxt
            l += 1
            if (l & -l) == l:
                return s.n
    # option: check(operate(data[l],data[l+1],...,data[r-1])) = True
    # を満たす最小の l を返す
    def min_left(s, r, check):
        assert 0 <= r <= s.n
        assert check(s.e)
        if r == 0:
            return 0
        d, op, z = s.d, s.op, s.z
        r += z
        sm = s.e
        while True:
            r -= 1
            while r > 1 and (r % 2):
                r >>= 1
            nxt = op(d[r], sm)
            if not check(nxt):
                while r < z:
                    r = 2 * r + 1
                    nxt = op(d[r], sm)
                    if check(nxt):
                        sm = nxt
                        r -= 1
                return r + 1 - z
            sm = nxt
            if (r & -r) == r:
                return 0
    # option: print(seg) で葉の値（元の配列）を表示する
    def __str__(s):
        return str([s.get(i) for i in range(s.n)])
def opmin(a,b): return min(a,b)
def opmax(a,b): return max(a,b)
emin = inf
emax = -inf
"""
-1以外の整数がすべてそろっているか
セグ木で2番目に大きい要素も持てばいいだけ？
"""
def op(a,b):
    tmp = [a[0],a[1],b[0],b[1]]
    tmp.sort(reverse=True)
    return (tmp[0],tmp[1])
e = (-inf,-inf)
N,Q = ms()
A = li()
segmax = segtree(A,opmax,emax)
for i in range(N):
    if A[i] == -1:
        A[i] = inf
segmin = segtree(A,opmin,emin)
for q in range(Q):
    f,i,x = ms()

    if f == 1:
        if x == -1:
            segmin.set(i-1,inf)
            segmax.set(i-1,-1)
        else:
            segmin.set(i-1,x)
            segmax.set(i-1,x)
    else:
        mi = segmin.prod(i-1,x)
        mx = segmax.prod(i-1,x)
        if mx == -1:
            print("Yes")
        elif mx != mi and mi != inf:
            print("No")
        else:
            print("Yes")