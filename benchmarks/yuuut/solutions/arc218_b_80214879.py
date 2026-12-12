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
x=mとして操作すると、それが消えて自分の番になる
m=1のときは0になって消えて自分の番になる
A=[2]のとき、m=2として操作するとまけでm=1とすると勝てる
m=1が特殊な状況でそれ以外はどうでもよさそう？
N=1なら、A=[1]だけ負けでそれ以外は勝ち
ソートされていると考えてよくて、操作の順によらず前から順に消えていく
N>1のとき、A[2:]で先手勝ちなら最後自分がm>0の操作をして相手に0を消させたらいい→何でも勝ち？
A[2:]で先手負けなら、自分がm=0の操作をしたい→1以外なら勝ちにできる
A=[1]はBob勝ち
Aは相異なると考えていい←これは嘘でこれはこれで考える必要がある
0が複数あれば偶奇でなんかなりそうで
複数あれば必ず相手のやりたいようにできる？
[1, 2, 3, 4, 5, 9]
[1,1,1,1,1,4]
A->
1 は先手負け
2は先手勝ち
1 1は先手負けるけど
2 2は先手勝てる、1以外の連続は先手勝ちにできそう
1 1 1も先手負け
2 2 2も先手勝ち
2 で先手負けにあえてできるか？
2引いたらできる
2 2 は？
2引いても相手が0を1個しか消さなかったら買ってしまう
222も同じ
→長さ2以上ならどう頑張っても先手勝ちなので、それまでの勝ち負けのまま←これ違うくない？
11...を相手に渡せばこっちが勝ち負けのどっちにもできる
なぜなら、0が2つ以上ある状態でこっちの番になって全部消すか1つだけ残すかでどうにでもできる
この盤面をもらった側が勝ちにできるし負けにもできる先手必勝
→長さ1ならそれ以前の勝ち負けがどっちにもできる先手必勝
1のときも考えると、
長さ1は先手勝ちだけなのでそれまでの勝ち負けのまま
長さ2以上ならこう手が有利なようにできる（つまりここはBob）
もらった側は勝敗を決められず、後攻が決められる、つまり先手必負
好きなようにできる区間があればその時点で先手負けでは
"""
def solve():
    N = ii()
    A = li()
    cnt = defaultdict(int)
    for a in A: cnt[a] += 1
    A = list(set(A))
    A.sort()
    B = A[:]
    for i in reversed(range(1,len(B))):
        B[i] -= B[i-1]
    # print(A)
    # print(B)
    f = "Bob"
    for i in reversed(range(len(B))):
        if B[i] == 1:
            if cnt[A[i]] == 1:
                pass
            else:
                f = "Bob"
        elif B[i] == 0:
            if cnt[A[i]] == 1:
                if f == "Alice": f = "Bob"
                else: f = "Alice"
            else:
                f = "Alice"
        else:
            if cnt[A[i]] == 1:
                f = "Alice"
            else:
                f = "Alice"
        # print(i,f)
    print(f)
for _ in range(ii()): solve()