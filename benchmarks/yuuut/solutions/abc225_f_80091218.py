# library: https://github.com/yu-0811/competitive-programming-library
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
# O(|S|)
# Z[i] := S[0:|S|) と S[i:|S|) の最長共通接頭辞の長さ
def z_algo(S):
    Z = [0] * len(S)
    Z[0] = len(S)
    i, j = 1, 0
    while i < len(S):
        # 一致する限り延長する
        while i + j < len(S) and S[j] == S[i + j]:
            j += 1
        Z[i] = j
        # 一文字も一致しないならコピーできないので次に進む
        if j == 0:
            i += 1
            continue
        k = 1
        # k+Z[k]>j なら1回目の登場の際にはみ出してしまっている
        # k+Z[k]=j なら2回目の登場の際にはみ出す可能性がある
        while k < j and k + Z[k] < j:
            Z[i + k] = Z[k]
            k += 1
        # まだ未確定なところまで i を進める
        i += k
        # j を i に合わせる
        j -= k
    return Z
# reference: https://info.atcoder.jp/entry/algorithm_lectures/lex_min_string_concatenation
def sort_by_concat(T: list[str]) -> list[str]:
    """
    文字列配列 T = [S_1, S_2, ...] の並べ替えであり、文字列を結合 S_1 + S_2 + ... したとき辞書順最小になる順番に並べ替えて返す
    T の辞書順ソートではない
    """
    # a, b の辞書順を返す
    def lexcmp(a: str, b: str) -> int:
        return (a > b) - (a < b)
    def cmp(x: tuple[str,list[int]], y: tuple[str,list[int]]) -> int:
        """
        a+b < b+a なら -1, a+b == b+a なら 0, a+b > b+a なら 1
        """
        a, za = x
        b, zb = y
        isrev = len(a) > len(b)
        if isrev:
            a,b = b,a
            za,zb = zb,za
        n, m = len(a), len(b)
        # 1. a と b[:n]
        f = lexcmp(a, b[:n])
        # 2, b[:m-n] と b[n:m]
        if f == 0 and n < m:
            k = m-n
            lcp = min(zb[n],k)
            # b[:m-n] != b[n:m] なら lcp の直後の文字で辞書順決まる
            if lcp < k:
                f = lexcmp(b[lcp], b[n + lcp])

        # 3. b[m-n:] と a
        if f == 0:
            f = lexcmp(b[m-n:], a)
        return -f if isrev else f
    def merge_sort(arr: list[tuple[str,list[int]]]):
        # arr の要素は (文字列, Z-array)
        if len(arr) <= 1:
            return arr
        mid = len(arr) // 2
        left = merge_sort(arr[:mid])
        right = merge_sort(arr[mid:])
        res = []
        i = j = 0
        while i < len(left) and j < len(right):
            if cmp(left[i], right[j]) <= 0:
                res.append(left[i])
                i += 1
            else:
                res.append(right[j])
                j += 1
        res.extend(left[i:])
        res.extend(right[j:])
        return res
    if T[0] == "":
        T.pop(0)
    Z = [z_algo(t) for t in T]
    TZ = list(zip(T, Z))
    return [s for s, z in merge_sort(TZ)]
N,K = ms()
S = sort_by_concat([input() for _ in range(N)])
# dp[i] = i個選んで最小の文字列
dp = ["" for k in range(K+1)]
for i in reversed(range(N)):
    for k in reversed(range(min(N-i,K))):
        if dp[k+1] == "" or S[i] + dp[k] < dp[k+1]:
            dp[k+1] = S[i]+dp[k]
    # print(dp)
print(dp[-1])