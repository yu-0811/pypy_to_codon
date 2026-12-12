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
ANS = []
def solve():
    N,X = ms()
    a = li()
    A = [a[0]]
    for i in range(1,N):
        if a[i] < A[-1]:
            A.append(a[i])
    ans = 0
    pq = [(-X,1)] # 閉区間で持つ
    for a in A:
        next = []
        while pq and -pq[0][0] >= a:
            r,c = heappop(pq)
            r *= -1
            while pq and -pq[0][0] == r:
                c += heappop(pq)[1]
            next.append((-(a-1),c*(r//a)))
            next.append((-(r%a),c))
        for r,c in next:
            if r == 0: ans += c
            else: heappush(pq,(r,c))
        # print(pq)
    for r,c in pq:
        ans += c
    global ANS; ANS.append(ans-1) # 問題が1以上だから0をひく
for _ in range(ii()):
    solve()
print(*ANS,sep="\n")