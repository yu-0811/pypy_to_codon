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
#/////////////////////////////////
from collections import defaultdict
class UnionFind():
  def __init__(self, n):
    self.n = n
    # 各頂点の親(1個上の要素)を記入
    # その頂点が根なら -1 以下の値
    # parents*-1 がその木のサイズ(要素数)
    self.parents = [-1] * n
  # 頂点xの根を返す関数
  # 根まで上にたどる
  # 経路圧縮で x から根までに通る頂点をすべて根につなぎなおす
  # 経路圧縮によってこの関数が返す値は変わらない(根を返すから)
  # O(α(N))
  def root(self, x):
    if self.parents[x] < 0: return x # xが根ならxを返す
    else:
      self.parents[x] = self.root(self.parents[x]) # 経路圧縮
      return self.parents[x]
  # マージ後の根を返す O(α(N))
  def union(self, x, y):
    x = self.root(x); y = self.root(y)
    if x == y: return x # x,y が同じグループならなにもしない
    # x,y は根であり、parents の値*-1 がその木のサイズ(要素数)
    # サイズが小さい方につなげる (union by size)
    if self.parents[x] > self.parents[y]: x, y = y, x # x が小さい方になるようにする
    self.parents[x] += self.parents[y] # サイズを更新
    self.parents[y] = x
    return x
  # 要素xが属するグループの要素数を返す O(α(N))
  def size(self, x): return -self.parents[self.root(x)]
  # x,yが同じグループか(連結か)を返す関数 O(α(N))
  def isSame(self, x, y): return self.root(x) == self.root(y)
  # xが属するグループの要素をリストで返す O(N)
  def members(self, x):
      root = self.root(x)
      return [i for i in range(self.n) if self.root(i) == root]
  # すべての根の要素をリストで返す O(N)
  def roots(self): return [i for i, x in enumerate(self.parents) if x < 0]
  # グループの数を返す O(N)
  def group_count(self): return len(self.roots())

  # すべてのグループをリストで返す O(N)
  def all_group_members(self):
    group_members = defaultdict(list)
    for i in range(self.n):
      root = self.root(i)
      group_members[root].append(i)
    return list(group_members.values())

N,M = ms()
uf = UnionFind(N)
edges = [li() for _ in range(M)]
ans = 0
g = N
for i,(u,v) in enumerate(reversed(edges)):
  u -= 1; v -= 1
  i = M - i
  if g > 2 or (g == 2 and uf.root(u) == uf.root(v)):
    if uf.root(u) != uf.root(v):
      g -= 1
    uf.union(u,v)
  else:
    ans += pow(2,i,mod)
    ans %= mod
assert g == 2
print(ans)