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
"""
x,A_iを先にmod B_iしてもいいからそうしておく
x+A_i < B_i なら x+A_i
そうでないなら x+A_i-B_i
だからx+A_i>B_iなるiがいくつですか？になる
A_iB_iが固定だからすぐわかるくね
x%B_iがむずい
x%B_1 + x%B_2 + x%B_3 ... がいくつか知りたい
それは本質的にこの問題と変わってなさそう
iが答えにどれだけ寄与するかを見るとaffine?
x->
1,2,0,1,2,0,1,2,...みたいなことになる
X+A_i%B_iをxを変数として区間に加算したい
-B_iだけ足したらいいんじゃないか
1,1,1,1,1,1,1,1,1でxたすと
1,2,3,4,5,6,7,...でB_1=3だから
0,0,1,1,1,2,2,消してあげて
これはimos乗るでしょう
乗らないかもわからない
b*((i-c)//b)
関数で乗せようとしてたけど、普通にB_iごとにB_i加算してあげたらいいだけでは
たぶん調和級数になっていけそうな気がする<-そんなことはなくてA_iが違うからまとめられなくてそうはできない？
整理すると、いまの式で行くと
x*N - Sum - (各iでB_iを引く分)
最後の項がimosで出せるよということ
"""
N = ii()
cnt = [0]*(5*10**5+1)
B = [0]*(5*10**5+1)
AB = defaultdict(int)
Sum = 0
for _ in range(N):
    a,b = ms()
    a %= b
    cnt[b] += 1
    Sum += a
    AB[(a,b)] += 1
for (a,b),i in AB.items():
    for x in range(b-a,5*10**5+1,b):
        B[x] += b*i
B = list(accumulate(B))
Q = ii()
ANS = []
for _ in range(Q):
    x = ii()
    ans = x*N + Sum - B[x]
    ANS.append(ans)
print("\n".join(map(str,ANS)))