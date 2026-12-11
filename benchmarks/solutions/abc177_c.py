import sys

MOD = 10**9 + 7
input = sys.stdin.buffer.readline

n = int(input())
a = list(map(int, input().split()))

prefix = 0
answer = 0
for value in a:
    answer = (answer + prefix * value) % MOD
    prefix = (prefix + value) % MOD

print(answer)
