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
"""
X = Y = Zなら全部0でいい
X = 3, Y = 4, Z = 6
0001111 (0*X, 1*Y)
000010101 (0*X, 01*Z)
1111010101 (1*Y, 01*Z)
1,1,2
01
001
101
1,1,1
01
01
10
1 1 3
0
000
000
2 2 3
00
000
000
2 3 3
000
000
000
"""
X,Y,Z = ms()
S = [[] for _ in range(3)]
def judge(S):
    # judge
    S = ["".join(S[i]) for i in range(3)]
    XX = 0
    for l in range(len(S[0])):
        for r in range(l+1,len(S[0])+1):
            if S[0][l:r] in S[1]:
                # print(S[0][l:r])
                XX = max(XX,r-l)
    assert X == XX, f"X={X}, XX={XX}"
    YY = 0
    for l in range(len(S[0])):
        for r in range(l+1,len(S[0])+1):
            if S[0][l:r] in S[2]:
                YY = max(YY,r-l)
    assert Y == YY
    ZZ = 0
    for l in range(len(S[1])):
        for r in range(l+1,len(S[1])+1):
            if S[1][l:r] in S[2]:
                ZZ = max(ZZ,r-l)
    assert Z == ZZ
if X == Y == Z:
    for i in range(3):
        for _ in range(X): S[i].append("0")
elif X == Y:
    for _ in range(X): S[0].append("0")
    for _ in range(Z): S[1].append("0")
    for _ in range(Z): S[2].append("0")
else:
    if X != 1:
        for _ in range(X): S[0].append("0")
    for _ in range(Y): S[0].append("1")
    for i in range(Z):
        if i%2==0:
            S[1].append("0")
        else: S[1].append("1")
    if X != 1:
        for _ in range(X): S[1].append("0")
    for _ in range(Y): S[2].append("1")
    for i in range(Z):
        if i%2==0: S[2].append("0")
        else: S[2].append("1")
for i in range(3):
    assert 1 <= len(S[i]) <= 1000
    print(len(S[i]), " ".join(S[i]))
judge(S)