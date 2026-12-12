# oj t -c "python3 main.py"
import sys,math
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
if len(sys.argv) == 2: sys.stdin = open(sys.argv[1])
#/////////////////////////////////
sys.setrecursionlimit(10**9)
class Node:
  def __init__(self):
    self.val_idx = defaultdict(list)
    self.child = defaultdict(Node)

N = ii()
A = [Node() for _ in range(N+1)]
for i in range(1,N+1):
    x,y = ms()
    A[x].val_idx[y].append(i)
    # A[x].child[y] = A[i]
    A[i] = A[x].child[y]
ans = []
def dfs(node):
    global ans
    tmp = list(node.val_idx.items())
    tmp.sort()
    for val,lis in tmp:
        for t in lis: ans.append(t)
        dfs(node.child[val])

dfs(A[0])
print(*ans)