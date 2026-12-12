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
N = input()
# dp[i][j][k][l] = i 桁目までで 数字 j を使ってて桁和を3で割った余りが k で N と一致してる/してない
dp = [[[[0]*2 for _ in range(4)] for _ in range(1024)] for _ in range(len(N)+1)]
# dp[0][0][0][1] = 1
# for i in range(1,len(N)-1): dp[i][0][0][0] = 1
n = int(N[0])
for num in range(1,min(10,n)+1):
    dp[1][(1<<num)][num%3][num==n] = 1
for i in range(2,len(N)+1):
    for num in range(1,10):
        dp[i][(1<<num)][num%3][0] = 1
    for j in range(1024):
        for k in range(3):
            for num in range(10):
                if int(N[i-1]) == num:
                    dp[i][j|(1<<num)][(k+num)%3][1] += dp[i-1][j][k][1]
                    dp[i][j|(1<<num)][(k+num)%3][0] += dp[i-1][j][k][0]
                    dp[i][j|(1<<num)][(k+num)%3][0] %= mod
                    dp[i][j|(1<<num)][(k+num)%3][1] %= mod
                else:
                    dp[i][j|(1<<num)][(k+num)%3][0] += dp[i-1][j][k][0]
                    if num < int(N[i-1]): dp[i][j|(1<<num)][(k+num)%3][0] += dp[i-1][j][k][1]
                    dp[i][j|(1<<num)][(k+num)%3][0] %= mod
# ANS = [[[0]*2 for _ in range(4)] for _ in range(1024)]
# for num in range(1,int(N)+1):
#     j = 0
#     tmp = num
#     while tmp > 0:
#         j |= (1<<(tmp%10))
#         tmp //= 10
#     k = num%3
#     f = num == int(N)
#     ANS[j][k][f] += 1
ans = 0
for j in range(1024):
    for k in range(3):
        # print(j,k)
        # assert sum(dp[len(N)][j][k]) == sum(ANS[j][k]), f"{dp[len(N)][j][k]}, {ANS[j][k]}"
        cnt = 0
        if k == 0: cnt += 1
        if (j>>3)&1 == 1: cnt += 1
        if j.bit_count() == 3: cnt += 1
        if cnt == 1:
            # if sum(dp[len(N)][j][k]) > 0: print(j,k,sum(dp[len(N)][j][k]))
            ans += sum(dp[len(N)][j][k])
            ans %= mod
print(ans)