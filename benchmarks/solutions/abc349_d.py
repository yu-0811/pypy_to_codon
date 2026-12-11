left, right = map(int, input().split())
answer = []

while left < right:
    length = 1 << ((right - left).bit_length() - 1)
    if left:
        length = min(length, left & -left)
    answer.append((left, left + length))
    left += length

print(len(answer))
for left, right in answer:
    print(left, right)
