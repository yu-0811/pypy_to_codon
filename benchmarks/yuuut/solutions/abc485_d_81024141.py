# library: https://github.com/yu-0811/competitive-programming-library
import sys,math;sys.setrecursionlimit(10**9)
# import pypyjit
# pypyjit.set_param('max_unroll_recursion=-1')
from collections import defaultdict,deque
from itertools import combinations,permutations,accumulate,product,chain
from bisect import bisect_left,bisect_right
from heapq import heappop,heappush,heapify
from array import array
from random import getrandbits
#from more_itertools import distinct_permutations,distinct_combinations
def input():return sys.stdin.readline().rstrip()
def ii(): return int(input())
def ms(): return map(int, input().split())
def li(): return list(map(int,input().split()))
inf = pow(10,18)
mod = 998244353
#//////////////////////////
class ZobristHash:
    def __init__(self, A, B):
        values = tuple(dict.fromkeys(chain(A, B)))
        # キーごとに最上位ビットを変え、異なる集合の XOR が衝突しないようにする。
        self.keys = [(1 << i) | getrandbits(i) for i in range(len(values))]
        self.countsA = self._prefix_counts(A, values)
        self.countsB = self._prefix_counts(B, values)
    @staticmethod
    def _prefix_counts(sequence, values):
        return [
            array("I", accumulate((item == value for item in sequence), initial=0))
            for value in values
        ]
    def _range_hash(self, counts, left, right):
        result = 0
        for key, prefix in zip(self.keys, counts):
            if prefix[right] > prefix[left]:
                result ^= key
        return result
    # 0-index の半開区間 [al, ar), [bl, br) の要素を集合として比較する。
    def isEqual(self, al, ar, bl, br):
        return self._range_hash(self.countsA, al, ar) == self._range_hash(self.countsB, bl, br)
N = ii()
S = input()
zh = ZobristHash(S, "ABC")
# 左の区間 S[:i] が成立する最小の i と、右の区間 S[j:] が成立する最大の j
L = max(S.find(c) for c in "ABC") + 1
R = min(S.rfind(c) for c in "ABC")
ans = 0
j = L
for i in range(L, R - 2):
    # i が右へ動いても、中央が成立する最小の j は左へ戻らない。
    while j <= R and not zh.isEqual(i, j, 0, 3):
        j += 1
    if j > R:
        break
    ans += R - j + 1
print(ans)