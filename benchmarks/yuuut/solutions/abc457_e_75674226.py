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
#////////////////////////////////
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
N,M = ms()
LR = [li() for _ in range(M)]
cnt = dict()
L,R = [[] for _ in range(N+1)], [[] for _ in range(N+1)]
IDX = dict()
LR.sort()
LL = []
RR = []
for i,(l,r) in enumerate(LR):
    L[l].append(r)
    R[r].append(l)
    LL.append(l)
    RR.append(r)
    if (l,r) not in cnt: cnt[(l,r)] = 1
    else: cnt[(l,r)] += 1
    if (l,r) not in IDX: IDX[(l,r)] = i
    # IDX[(l,r)] = i
for l in L:
    l.sort()
for r in R:
    r.sort()
seg = segtree(RR,min,inf)
Q = ii()
ans = []
for _ in range(Q):
    s,t = ms()
    if (s,t) in cnt and cnt[(s,t)] >= 1:
        if cnt[(s,t)] >= 2:
            ans.append('Yes')
            continue
        # [s,t] に完全に包含されるようなものがあればいい
        l = bisect_left(LL,s)
        r = bisect_right(LL,t)
        seg.set(IDX[(s,t)], inf)
        if s <= seg.prod(l,r) <= t:
            ans.append('Yes')
        else:
            ans.append('No')
        seg.set(IDX[(s,t)], t)
        continue
    # tmp = bisect_left(L[s],s)
    # # print(L[s],tmp)
    # if not 0 <= tmp < len(L[s]):
    #     print("No")
    #     continue
    # min_s = L[s][tmp]
    tmp = bisect_right(L[s],t-1)
    # print(L[s],tmp)
    if not 0 < tmp <= len(L[s]):
        ans.append('No')
        continue
    max_s = L[s][tmp-1]
    tmp = bisect_left(R[t],s+1)
    # print(R[t],tmp)
    if not 0 <= tmp < len(R[t]):
        ans.append('No')
        continue
    min_t = R[t][tmp]
    # tmp = bisect_right(R[t],t)
    # # print(R[t],tmp)
    # if not 0 <= tmp <= len(R[t]):
    #     ans.append('No')
    #     continue
    # max_t = R[t][tmp-1]
    # print(max_s,min_t)
    if min_t-1 <= max_s or min_t <= max_s+1: ans.append('Yes')
    else: ans.append('No')
print("\n".join(ans))