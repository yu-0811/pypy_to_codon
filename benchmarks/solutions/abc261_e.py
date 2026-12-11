import sys

input = sys.stdin.buffer.readline
n, x = map(int, input().split())

# Each mask is the result of applying the current prefix to uniform bits.
zero = 0
one = (1 << 30) - 1
answer = []

for _ in range(n):
    t, a = map(int, input().split())
    if t == 1:
        zero &= a
        one &= a
    elif t == 2:
        zero |= a
        one |= a
    else:
        zero ^= a
        one ^= a
    x = (zero & ~x) | (one & x)
    answer.append(str(x))

print("\n".join(answer))
