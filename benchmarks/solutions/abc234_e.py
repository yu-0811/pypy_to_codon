x = int(input())
length = len(str(x))
answer = 10**length - 1

for first in range(1, 10):
    for step in range(-9, 10):
        last = first + (length - 1) * step
        if 0 <= last <= 9:
            value = 0
            digit = first
            for _ in range(length):
                value = 10 * value + digit
                digit += step
            if x <= value < answer:
                answer = value

print(answer)
