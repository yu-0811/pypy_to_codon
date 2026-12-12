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
    def _rebuild(s, p):
        d, op = s.d, s.op
        while p > 1:
            p >>= 1
            d[p] = op(d[2 * p], d[2 * p + 1])
    # 1 点更新
    def set(s, p, x):
        assert 0 <= p < s.n
        p += s.z
        s.d[p] = x
        s._rebuild(p)
    # 元の配列の p 番目の要素を取得
    def get(s, p):
        assert 0 <= p < s.n
        return s.d[p + s.z]
    # [l,r) の演算結果を返す
    def prod(s, l, r):
        assert 0 <= l <= r <= s.n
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
        assert 0 <= p < s.n
        p += s.z
        s.d[p] += x
        s._rebuild(p)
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
def op(a,b): return max(a,b)
e = -inf
"""
頂点1はQ_2とそれ以上の頂点のみを含む
減少するときはその直前の頂点に必ず含まれる
だから4-2が確定
親になりうるのが何個ですか？だけわかればいい？
1 1 2 1 4
dp[i] = iまでのつけ方何通り
自分よりでかいのが出てくるその時までできるからやるだけ？
"""
N = ii()
Q = li()
ans = 1
seg = segtree([0]*(N+1),op,e)
for i in range(1,N):
    res = seg.prod(Q[i],N+1)
    ans *= (i-res)
    ans %= mod
    seg.set(Q[i],i)
print(ans)