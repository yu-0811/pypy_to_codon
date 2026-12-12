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
class lazy_segtree:  # すべて 0-index
    def _update(self, k):
        self.data[k] = self.op(self.data[2 * k], self.data[2 * k + 1])
    def _all_apply(self, k, f):
        self.data[k] = self.mapping(f, self.data[k])
        if k < self.size:
            self.lz[k] = self.composition(f, self.lz[k])
    def _push(self, k):
        self._all_apply(2 * k, self.lz[k])
        self._all_apply(2 * k + 1, self.lz[k])
        self.lz[k] = self.identity
    def __init__(self, V, OP, E, MAPPING, COMPOSITION, ID):
        self.n = len(V)
        self.log = (self.n - 1).bit_length()
        self.size = 1 << self.log
        self.data = [E for i in range(2 * self.size)]
        self.lz = [ID for i in range(self.size)]
        self.e = E
        self.op = OP
        self.mapping = MAPPING
        self.composition = COMPOSITION
        self.identity = ID
        for i in range(self.n):
            self.data[self.size + i] = V[i]
        for i in range(self.size - 1, 0, -1):
            self._update(i)
    # 一点更新
    def set(self, p, x):
        assert 0 <= p and p < self.n
        p += self.size
        for i in range(self.log, 0, -1):
            self._push(p >> i)
        self.data[p] = x
        for i in range(1, self.log + 1):
            self._update(p >> i)
    # data[p] を取得する
    def get(self, p):
        assert 0 <= p and p < self.n
        p += self.size
        for i in range(self.log, 0, -1):
            self._push(p >> i)
        return self.data[p]
    # 区間 [l,r) の演算結果を返す
    def prod(self, l, r):
        assert 0 <= l and l <= r and r <= self.n
        if l == r:
            return self.e
        l += self.size
        r += self.size
        for i in range(self.log, 0, -1):
            if ((l >> i) << i) != l:
                self._push(l >> i)
            if ((r >> i) << i) != r:
                self._push(r >> i)
        sml, smr = self.e, self.e
        while l < r:
            if l & 1:
                sml = self.op(sml, self.data[l])
                l += 1
            if r & 1:
                r -= 1
                smr = self.op(self.data[r], smr)
            l >>= 1
            r >>= 1
        return self.op(sml, smr)
    # 全区間の演算結果を返す
    def all_prod(self):
        return self.data[1]
    # 一点に対して操作する
    # あんまわからん
    def apply_point(self, p, f):
        assert 0 <= p and p < self.n
        p += self.size
        for i in range(self.log, 0, -1):
            self._push(p >> i)
        self.data[p] = self.mapping(f, self.data[p])
        for i in range(1, self.log + 1):
            self._update(p >> i)
    # 区間操作
    # f は mapping に与える引数の f
    def apply(self, l, r, f):
        assert 0 <= l and l <= r and r <= self.n
        if l == r:
            return
        l += self.size
        r += self.size
        for i in range(self.log, 0, -1):
            if ((l >> i) << i) != l:
                self._push(l >> i)
            if ((r >> i) << i) != r:
                self._push((r - 1) >> i)
        l2, r2 = l, r
        while l < r:
            if l & 1:
                self._all_apply(l, f)
                l += 1
            if r & 1:
                r -= 1
                self._all_apply(r, f)
            l >>= 1
            r >>= 1
        l, r = l2, r2
        for i in range(1, self.log + 1):
            if ((l >> i) << i) != l:
                self._update(l >> i)
            if ((r >> i) << i) != r:
                self._update((r - 1) >> i)
    # check(operate(data[l],data[l+1],...,data[r-1])) = True
    # を満たす最大の r を返す
    def max_right(self, l, check):
        assert 0 <= l and l <= self.n
        assert check(self.e)
        if l == self.n:
            return self.n
        l += self.size
        for i in range(self.log, 0, -1):
            self._push(l >> i)
        sm = self.e
        while 1:
            while l % 2 == 0:
                l >>= 1
            if not (check(self.op(sm, self.data[l]))):
                while l < self.size:
                    self._push(l)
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
        for i in range(self.log, 0, -1):
            self._push((r - 1) >> i)
        sm = self.e
        while 1:
            r -= 1
            while r > 1 and (r % 2):
                r >>= 1
            if not (check(self.op(self.data[r], sm))):
                while r < self.size:
                    self._push(r)
                    r = 2 * r + 1
                    if check(self.op(self.data[r], sm)):
                        sm = self.op(self.data[r], sm)
                        r -= 1
                return r + 1 - self.size
            sm = self.op(self.data[r], sm)
            if (r & -r) == r:
                break
        return 0
# data の単位元
e = -inf
# lazy の単位元
# 区間更新なら lazy としてとりえない値にする
ide = 0
# 区間に対して行いたい演算
def operate(a, b):
    return max(a,b)
# 遅延させていた操作をdataに伝搬させる関数
# f が遅延させた操作、x がdata
# ex. 区間加算なら f+x
def mapping(f, x):
    # 区間更新なら
    # if f==ide: return x
    return f + x
# 既に遅延させていた操作にさらに操作を追加する関数
# f が追加する操作、g がいままでの操作
def composition(f, g):
    # 区間更新なら
    # if f==ide: return g
    return f + g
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
def sop(a,b): return a+b
se = 0
"""
Bの降順
降順ソートしたとして i 個目の返事を得るのが
sum_{j<=i}(A_j) + B_i
A変更クエリは、返事を得る時刻を遅延セグに乗せておいて、[i,最後)に区間加算で更新できる
B変更クエリは、クエリ先読みで全部のBをソートしておいて、セグ木で1点更新？<-これだとAの更新クエリはどうやるんですか
"""
# inf=100
N,Q = ms()
A = li()
B = li()
BB = B[:]
C = B[:]
query = []
for _ in range(Q):
    f,i,x = ms()
    i -= 1
    query.append((f,i,x))
    if f == 1:
        pass
    else:
        BB[i] = x
        C.append(BB[i])
start = dict()
idx = defaultdict(list)
C.sort(reverse=True)
for i in range(len(C)):
    if i == 0 or C[i-1]!=C[i]:
        start[C[i]] = i
    idx[C[i]].append(i)
for k in idx.keys():
    idx[k] = idx[k][::-1]
S = [-inf]*len(C)
AA = [0]*len(C)
D = [(B[i],i) for i in range(N)]
D.sort(reverse=True)
acc = 0
now = [inf]*N
for i in range(N):
    acc += A[D[i][1]]
    j = idx[D[i][0]].pop()
    S[j] = acc+D[i][0]
    now[D[i][1]] = j
    AA[j] = A[D[i][1]]
# print(S)
lzseg = lazy_segtree(S,operate,e,mapping,composition,ide)
seg = segtree(AA,sop,se) # 区間和
for f,i,x in query:
    if f == 1:
        lzseg.apply(now[i],len(C),-A[i]+x)
        A[i] = x
        # print("set",now[i],x,"prev",seg.get(now[i]))
        seg.set(now[i],x)
    else:
        j = now[i]
        # A[i]を引く
        lzseg.apply(j,len(C),-A[i])
        lzseg.set(j,-inf)
        # print(seg.get(j))
        assert seg.get(j)!=0
        seg.set(j,0)
        # 新しい場所
        new = idx[x].pop()
        # print(new)
        ## Aの累積
        acc = seg.prod(0,new)
        ## セット
        # print(acc,x,A[i])
        lzseg.set(new,acc+x)
        ## Aの累積を流す
        lzseg.apply(new,len(C),A[i])
        ## Aの記録
        seg.set(new,A[i])
        ## 位置の更新
        now[i] = new
    # print(now)
    print(lzseg.all_prod())