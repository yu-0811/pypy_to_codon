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
def solve():
    S = input()
    que = []
    for s in S:
        if s == "A":
            que.append(s)
        elif s == "B":
            while len(que)>=2 and que[-1] == "B" and que[-2] == "A":
                que.pop(); que.pop()
            que.append(s)
        else:
            if len(que)>=2 and que[-1] == "B" and que[-2] == "A":
                que.pop(); que.pop()
            elif que and que[-1] == "A":
                while que and que[-1] == "A":
                    que.pop()
                if len(que)>=2 and que[-1] == "B" and que[-2] == "A":
                    que.pop(); que.pop()
                else:
                    que.append(s)
            else:
                que.append(s)
    # print(que)
    S = "".join(que)
    que = []
    for s in S:
        if s == "A":
            que.append(s)
        elif s == "B":
            if que and que[-1] == "A":
                que.pop()
            else:
                que.append(s)
        else:
            que.append(s)
    # print(que,len(que))
    print(len(que) - que.count("A"))
for _ in range(ii()): solve()