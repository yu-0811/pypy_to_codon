# https://github.com/yu-0811/competitive-programming-library/blob/a4f6586f30b0afe4e9b3dca22eb5fa0e963dbdc8/algorithm_library/python/data_structure/TupleLazySegtree.py
# タプルは成分ごとの配列に、整数は通常のリストに格納する遅延セグ木。
# タプルの側だけ成分数に合う Columns クラスを指定する。
# TupleLazySegtree(v, op, (0, 0), mp, comp, 0, columns=Columns2)      # 値だけタプル
# TupleLazySegtree(v, op, 0, mp, comp, (1, 0), lazy_columns=Columns2) # 作用だけタプル
# TupleLazySegtree(v, op, e, mp, comp, ide, Columns2, Columns2)       # 両方タプル
# LazySegtree.py を写経済みなら、必要な Columns クラスを追加し、
# __init__ を下のものに差し替えればよい。pend は常に bytearray を使う。


class Columns2:
    __slots__ = ("a", "b")

    def __init__(s, n, e):
        s.a = [e[0]] * n
        s.b = [e[1]] * n

    def __getitem__(s, i):
        return s.a[i], s.b[i]

    def __setitem__(s, i, x):
        s.a[i], s.b[i] = x


class Columns3:
    __slots__ = ("a", "b", "c")

    def __init__(s, n, e):
        s.a = [e[0]] * n
        s.b = [e[1]] * n
        s.c = [e[2]] * n

    def __getitem__(s, i):
        return s.a[i], s.b[i], s.c[i]

    def __setitem__(s, i, x):
        s.a[i], s.b[i], s.c[i] = x

class Columns4:
    __slots__ = ("a", "b", "c", "d")

    def __init__(s, n, e):
        s.a = [e[0]] * n
        s.b = [e[1]] * n
        s.c = [e[2]] * n
        s.d = [e[3]] * n

    def __getitem__(s, i):
        return s.a[i], s.b[i], s.c[i], s.d[i]

    def __setitem__(s, i, x):
        s.a[i], s.b[i], s.c[i], s.d[i] = x

class Columns5:
    __slots__ = ("a", "b", "c", "d", "e")

    def __init__(s, n, e):
        s.a = [e[0]] * n
        s.b = [e[1]] * n
        s.c = [e[2]] * n
        s.d = [e[3]] * n
        s.e = [e[4]] * n

    def __getitem__(s, i):
        return s.a[i], s.b[i], s.c[i], s.d[i], s.e[i]

    def __setitem__(s, i, x):
        s.a[i], s.b[i], s.c[i], s.d[i], s.e[i] = x

class Columns6:
    __slots__ = ("a", "b", "c", "d", "e", "f")

    def __init__(s, n, e):
        s.a = [e[0]] * n
        s.b = [e[1]] * n
        s.c = [e[2]] * n
        s.d = [e[3]] * n
        s.e = [e[4]] * n
        s.f = [e[5]] * n

    def __getitem__(s, i):
        return s.a[i], s.b[i], s.c[i], s.d[i], s.e[i], s.f[i]

    def __setitem__(s, i, x):
        s.a[i], s.b[i], s.c[i], s.d[i], s.e[i], s.f[i] = x

class TupleLazySegtree:
    def __init__(s, v, op, e, mp, comp, ide, columns=None, lazy_columns=None):
        s.n = len(v)
        s.log = (max(1, s.n) - 1).bit_length()
        z = s.z = 1 << s.log
        s.e = tuple(e) if columns is not None else e
        s.ide = tuple(ide) if lazy_columns is not None else ide
        s.op = op
        s.mp = mp
        s.comp = comp
        d = s.d = columns(2 * z, s.e) if columns is not None else [e] * (2 * z)
        s.lz = lazy_columns(z, s.ide) if lazy_columns is not None else [ide] * z
        s.pend = bytearray(z)  # 各内部ノードに未伝播のタグがあるか
        for i, value in enumerate(v, z):  # Columns はスライス代入できないので1点ずつ
            d[i] = value
        for i in range(z - 1, 0, -1):
            d[i] = op(d[2 * i], d[2 * i + 1])

    def _all_apply(s, k, f):
        s.d[k] = s.mp(f, s.d[k])
        if k < s.z:
            s.lz[k] = s.comp(f, s.lz[k]) if s.pend[k] else f
            s.pend[k] = 1

    def _push(s, k):
        if not s.pend[k]:
            return
        f = s.lz[k]
        s.pend[k] = 0
        s._all_apply(k << 1, f)
        s._all_apply((k << 1) | 1, f)

    def set(s, p, x):
        """p 番目の値を x に更新する。"""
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

    def get(s, p):
        assert 0 <= p < s.n
        push = s._push
        p += s.z
        for i in range(s.log, 0, -1):
            push(p >> i)
        return s.d[p]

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

    def all_prod(s):
        return s.d[1]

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

    def max_right(s, l, check):
        """check(prod(l, r)) を満たす最大の r。check(e) が真で単調であること。"""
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

    def min_left(s, r, check):
        """check(prod(l, r)) を満たす最小の l。check(e) が真で単調であること。"""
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
            while r > 1 and r % 2:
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

    def __str__(s):
        return str([s.get(i) for i in range(s.n)])
