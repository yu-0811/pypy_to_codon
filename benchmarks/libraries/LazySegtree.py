# https://github.com/yu-0811/competitive-programming-library/blob/46562cc68da311eab4b0fc2e09619cff4b5dab45/algorithm_library/python/data_structure/LazySegtree.py
class _LazyColumns:
    # PyPy では整数列を成分別に持つと、長寿命のタプルを大量に保持せずに済む。
    def __init__(s, n, e):
        s.a, s.b = [e[0]] * n, [e[1]] * n
        s.c = [e[2]] * n if len(e) == 3 else None
        s.rows = None

    def __getitem__(s, i):
        if s.rows is not None:
            return s.rows[i]
        if s.c is None:
            return s.a[i], s.b[i]
        return s.a[i], s.b[i], s.c[i]

    def __setitem__(s, i, x):
        if s.rows is not None:
            s.rows[i] = x
        elif s.c is None and type(x) is tuple and len(x) == 2:
            s.a[i], s.b[i] = x
        elif s.c is not None and type(x) is tuple and len(x) == 3:
            s.a[i], s.b[i], s.c[i] = x
        else:
            # 値が単位元と異なる型・成分数なら通常のリストに戻す。
            s.rows = [s[j] for j in range(len(s.a))]
            s.a = s.b = s.c = None
            s.rows[i] = x


def _lazy_storage(n, e):
    if type(e) is tuple and len(e) in (2, 3) and all(type(x) is int for x in e):
        return _LazyColumns(n, e)
    return [e] * n


class lazy_segtree:  # すべて 0-index
    def _all_apply(s, k, f):
        s.d[k] = s.mp(f, s.d[k])
        if k >= s.z:
            return
        if s.pend is None:
            s.lz[k] = s.comp(f, s.lz[k])
        else:
            # 未伝播の操作がなければ合成を省略できる。
            s.lz[k] = s.comp(f, s.lz[k]) if s.pend[k] else f
            s.pend[k] = 1

    def _push(s, k):
        lz, pend = s.lz, s.pend
        if pend is None:
            f = lz[k]
            if f is s.ide:
                return
            lz[k] = s.ide
        else:
            if not pend[k]:
                return
            f = lz[k]
            pend[k] = 0
        s._all_apply(k << 1, f)
        s._all_apply((k << 1) | 1, f)

    def __init__(s, v, op, e, mp, comp, ide):
        s.n = len(v)
        s.log = (s.n - 1).bit_length()
        z = s.z = 1 << s.log
        d = s.d = _lazy_storage(2 * z, e)
        s.lz = _lazy_storage(z, ide)
        # 列ごとに持つ場合は取得時にタプルを作り直すので、単位元との is 比較は使えない。
        s.pend = bytearray(z) if isinstance(s.lz, _LazyColumns) else None
        s.e = e
        s.op = op
        s.mp = mp
        s.comp = comp
        s.ide = ide
        for i, x in enumerate(v, z):
            d[i] = x
        for i in range(z - 1, 0, -1):
            d[i] = op(d[2 * i], d[2 * i + 1])

    def _push_bounds(s, l, r):
        push = s._push
        # 境界が揃わず、伝播・再計算が必要になる最初の段
        left = (l & -l).bit_length()
        right = (r & -r).bit_length()
        # 共通の祖先は右端の経路で一度だけ処理する。
        split = min(s.log + 1, (l ^ r).bit_length())
        for i in range(s.log, right - 1, -1):
            push(r >> i)
        for i in range(split - 1, left - 1, -1):
            push(l >> i)
        return left, right, split

    # 区間 [l,r) の演算結果を返す
    def prod(s, l, r):
        assert 0 <= l <= r <= s.n
        if l == r:
            return s.e
        if l == 0 and r == s.n:
            return s.d[1]
        d, op = s.d, s.op
        l += s.z
        r += s.z
        s._push_bounds(l, r)
        sml = smr = s.e
        while l < r:
            if l & 1:
                sml = op(sml, d[l])
                l += 1
            if r & 1:
                smr = op(d[r - 1], smr)
            l >>= 1
            r >>= 1
        return op(sml, smr)

    # 区間操作
    # f は mp に与える引数の f
    def apply(s, l, r, f):
        assert 0 <= l <= r <= s.n
        if l == r:
            return
        d, op, z = s.d, s.op, s.z
        l += z
        r += z
        left, right, split = s._push_bounds(l, r)
        l2, r2 = l, r
        while l < r:
            if l & 1:
                s._all_apply(l, f)
                l += 1
            if r & 1:
                r -= 1
                s._all_apply(r, f)
            l >>= 1
            r >>= 1
        for i in range(left, split):
            k = l2 >> i
            d[k] = op(d[2 * k], d[2 * k + 1])
        for i in range(right, s.log + 1):
            k = r2 >> i
            d[k] = op(d[2 * k], d[2 * k + 1])

    # option: 一点更新
    def set(s, p, x):
        assert 0 <= p < s.n
        d, op, push = s.d, s.op, s._push
        p += s.z
        for i in range(s.log, 0, -1):
            push(p >> i)
        d[p] = x
        p >>= 1
        while p:
            d[p] = op(d[2 * p], d[2 * p + 1])
            p >>= 1

    # option: d[p] を取得する
    def get(s, p):
        assert 0 <= p < s.n
        push = s._push
        p += s.z
        for i in range(s.log, 0, -1):
            push(p >> i)
        return s.d[p]

    # option: 一点に対して操作する
    def apply_point(s, p, f):
        assert 0 <= p < s.n
        d, op, push = s.d, s.op, s._push
        p += s.z
        for i in range(s.log, 0, -1):
            push(p >> i)
        d[p] = s.mp(f, d[p])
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
        d, op, push = s.d, s.op, s._push
        z = s.z
        l += z
        for i in range(s.log, 0, -1):
            push(l >> i)
        sm = s.e
        while True:
            while l % 2 == 0:
                l >>= 1
            nxt = op(sm, d[l])
            if not check(nxt):
                while l < z:
                    push(l)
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
        d, op, push = s.d, s.op, s._push
        z = s.z
        r += z
        for i in range(s.log, 0, -1):
            push((r - 1) >> i)
        sm = s.e
        while True:
            r -= 1
            while r > 1 and (r % 2):
                r >>= 1
            nxt = op(d[r], sm)
            if not check(nxt):
                while r < z:
                    push(r)
                    r = 2 * r + 1
                    nxt = op(d[r], sm)
                    if check(nxt):
                        sm = nxt
                        r -= 1
                return r + 1 - z
            sm = nxt
            if (r & -r) == r:
                return 0

    # option: print(seg) で遅延を反映した要素を表示（O(N log N)）
    def __str__(s):
        return str([s.get(i) for i in range(s.n)])


# data の単位元
e = 0
# lazy の単位元
# 区間更新なら lazy としてとりえない値にする
ide = 0


# 区間に対して行いたい演算
def op(a, b):
    return a + b


# 遅延させていた操作をdataに伝搬させる関数
# f が遅延させた操作、x がdata
# ex. 区間加算なら f+x
def mp(f, x):
    # 区間更新なら
    # if f==ide: return x
    return f + x


# 既に遅延させていた操作にさらに操作を追加する関数
# f が追加する操作、g がいままでの操作
def comp(f, g):
    # 区間更新なら
    # if f==ide: return g
    return f + g
