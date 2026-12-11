from collections import Counter
from math import factorial

n, k = map(int, input().split())
counts = list(Counter(input()).values())
path = [0] * n


def count_arrangements(length):
    if length == n:
        return 1

    result = 0
    for letter, count in enumerate(counts):
        if count == 0:
            continue
        path[length] = letter
        if length >= k - 1 and path[length - k + 1] == letter:
            window = path[length - k + 1:length + 1]
            if window == window[::-1]:
                continue

        counts[letter] -= 1
        result += count_arrangements(length + 1)
        counts[letter] += 1
    return result


if len(counts) == n:
    print(factorial(n))
else:
    print(count_arrangements(0))
