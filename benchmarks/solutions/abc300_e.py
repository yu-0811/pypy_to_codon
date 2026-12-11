from functools import cache

MOD = 998244353
INV5 = pow(5, MOD - 2, MOD)


@cache
def probability(n):
    if n == 1:
        return 1

    total = 0
    for d in range(2, 7):
        if n % d == 0:
            total += probability(n // d)
    # Rolls of 1 leave the product unchanged.
    return total * INV5 % MOD


n = int(input())
print(probability(n))
