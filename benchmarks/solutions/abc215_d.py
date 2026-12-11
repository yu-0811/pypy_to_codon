import sys
from math import isqrt

input = sys.stdin.buffer.readline

n, m = map(int, input().split())
a = set(map(int, input().split()))

limit = max(a)
spf = list(range(limit + 1))
for p in range(2, isqrt(limit) + 1):
    if spf[p] == p:
        for multiple in range(p * p, limit + 1, p):
            if spf[multiple] == multiple:
                spf[multiple] = p

primes = set()
for value in a:
    while value > 1:
        p = spf[value]
        primes.add(p)
        value //= p

allowed = [True] * (m + 1)
for p in primes:
    for multiple in range(p, m + 1, p):
        allowed[multiple] = False

answer = [k for k in range(1, m + 1) if allowed[k]]
print(len(answer))
print("\n".join(map(str, answer)))
