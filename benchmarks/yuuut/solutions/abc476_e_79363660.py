import sys,math;sys.setrecursionlimit(10**9)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
#from more_itertools import distinct_permutations,distinct_combinations
readline = sys.stdin.buffer.readline
def input():return sys.stdin.readline().rstrip()
def ii(): return int(input())
def ms(): return map(int, input().split())
def li(): return list(map(int,input().split()))
inf = pow(10,18)
mod = 998244353
#//////////////////////////
from warnings import warn
class segtree:  # すべて 0-index
    def __init__(self, V, OP, E):
        self.n = len(V)
        self.op = OP
        self.e = E
        self.log = (self.n - 1).bit_length()
        self.size = 1 << self.log
        self.data = [E for i in range(2 * self.size)]
        for i in range(self.n):
            self.data[self.size + i] = V[i]
        for i in range(self.size - 1, 0, -1):
            self._update(i)
    # 1 点更新
    def set(self, p, x):
        assert 0 <= p and p < self.n
        p += self.size
        self.data[p] = x
        for i in range(1, self.log + 1):
            self._update(p >> i)
    # 1 点加算
    def add(self, p, x):
        assert 0 <= p and p < self.n
        p += self.size
        self.data[p] += x
        for i in range(1, self.log + 1):
            self._update(p >> i)
    # 元の配列の p 番目の要素を取得
    def get(self, p):
        assert 0 <= p and p < self.n
        return self.data[p + self.size]
    # [l,r) の演算結果を返す
    def prod(self, l, r):
        assert 0 <= l and l <= r and r <= self.n
        if l == r:
            warn("l=r in prod(l,r)")
            return self.e
        sml = self.e
        smr = self.e
        l += self.size
        r += self.size
        while l < r:
            if l & 1:
                sml = self.op(sml, self.data[l])
                l += 1
            if r & 1:
                smr = self.op(self.data[r - 1], smr)
                r -= 1
            l >>= 1
            r >>= 1
        return self.op(sml, smr)
    # 全区間の演算結果を返す
    def all_prod(self):
        return self.data[1]
    # check(operate(data[l],data[l+1],...,data[r-1])) = True
    # を満たす最大の r を返す
    def max_right(self, l, check):
        assert 0 <= l and l <= self.n
        assert check(self.e)
        if l == self.n:
            return self.n
        l += self.size
        sm = self.e
        while True:
            while l % 2 == 0:
                l >>= 1
            if not (check(self.op(sm, self.data[l]))):
                while l < self.size:
                    l = 2 * l
                    if check(self.op(sm, self.data[l])):
                        sm = self.op(sm, self.data[l])
                        l += 1
                return l - self.size
            sm = self.op(sm, self.data[l])
            l += 1
            if (l & -l) == l:
                break
        return self.n
    # check(operate(data[l],data[l+1],...,data[r-1])) = True
    # を満たす最小の l を返す
    def min_left(self, r, check):
        assert 0 <= r and r <= self.n
        assert check(self.e)
        if r == 0:
            return 0
        r += self.size
        sm = self.e
        while True:
            r -= 1
            while r > 1 and (r % 2):
                r >>= 1
            if not (check(self.op(self.data[r], sm))):
                while r < self.size:
                    r = 2 * r + 1
                    if check(self.op(self.data[r], sm)):
                        sm = self.op(self.data[r], sm)
                        r -= 1
                return r + 1 - self.size
            sm = self.op(self.data[r], sm)
            if (r & -r) == r:
                break
        return 0
    def _update(self, k):
        self.data[k] = self.op(self.data[2 * k], self.data[2 * k + 1])
    def __str__(self):
        return str([self.get(i) for i in range(self.n)])
def op_min(a,b):
    if a[0] > b[0]:
        return b
    else:
        return a

def op_max(a,b):
    if a[0] < b[0]:
        return b
    else:
        return a
N,M = ms()
P = li()
Q = [(P[i],i) for i in range(N)]
minseg = segtree(Q,op_min,(inf,N+1))
maxseg = segtree(Q,op_max,(-inf,N+1))
for _ in range(M):
    l,r = ms()
    l -= 1
    mi,i = minseg.prod(l,r)
    ma,j = maxseg.prod(l,r)
    minseg.set(i,(ma,i))
    maxseg.set(i,(ma,i))
    minseg.set(j,(mi,j))
    maxseg.set(j,(mi,j))
ans = []
for i in range(N):
    ans.append(minseg.get(i)[0])
print(*ans)