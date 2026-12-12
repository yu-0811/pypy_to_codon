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
class RollingHash:
    def __init__(self, S, base=1237, mod=(1 << 61) - 1):
        N = len(S)
        ord_base = ord("a")
        self.base = base
        self.mod = mod
        h = self.hash = [0] * (N + 1)
        p = self.base_pow = [1] * (N + 1)
        for idx, s in enumerate(S):
            p[idx + 1] = p[idx] * base % mod
            tmp = ord(s) - ord_base + 1  # 0 を割り当ててはいけない
            h[idx + 1] = (h[idx] * self.base + tmp) % mod
    def get_hash(self, l, r):  # [l, r)
        return (self.hash[r] - self.hash[l] * self.base_pow[r - l]) % self.mod
N = ii()
base = ord("0")
A = li()
B = li()
if A == B:
    exit(print(("Yes")))
SA,SB = ["$"],["$"]
for i in range(N):
    SA.append(chr(A[i]+base))
    SB.append(chr(B[i]+base))
SA.append("$")
SB.append("$")
SA = "".join(SA)
SB = "".join(SB)
base = N+2
rl = RollingHash(SA+SB)
idx = [[0] for i in range(N+1)]
for i in range(N):
    idx[int(B[i])].append(i+1)
for i in range(1,N+1):
    idx[i].append(N+1)
def megru_bisect(judge, ng, ok):
    while abs(ok - ng) > 1:
        mid = (ok + ng) // 2
        if judge(mid):  # 条件を満たすなら
            ok = mid
        else:
            ng = mid
    return ng, ok
for i in range(1,N+1):
    v = int(A[i-1])
    I = i
    if rl.get_hash(i+1,N+2) == rl.get_hash(i+1+base,N+2+base):
        tmp = bisect_left(idx[v],i)
        def judge(mid):
            j = idx[v][mid]
            ah = rl.get_hash(j,I)
            bh = rl.get_hash(j+1+base,I+1+base)
            return ah == bh
        ng,ok = megru_bisect(judge,0,tmp)
        j = idx[v][ok]
        if ok != tmp and rl.get_hash(0,j) == rl.get_hash(0+base,j+base):
            exit(print("Yes"))

    if rl.get_hash(0,i) == rl.get_hash(0+base,i+base):
        tmp = bisect_right(idx[v],i)
        def judge(mid):
            j = idx[v][mid]
            ah = rl.get_hash(I+1,j+1)
            bh = rl.get_hash(I+base,j+base)
            return ah == bh
        ng,ok = megru_bisect(judge,len(idx[v])-1,tmp-1)

        j = idx[v][ok]
        if ok != tmp-1 and rl.get_hash(j+1,N+2) == rl.get_hash(j+1+base,N+2+base):
            exit(print("Yes"))
print("No")