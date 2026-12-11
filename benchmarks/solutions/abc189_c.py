n = int(input())
oranges = list(map(int, input().split()))

answer = 0
stack = []
for right, count in enumerate(oranges + [0]):
    left = right
    while stack and stack[-1][1] > count:
        left, height = stack.pop()
        answer = max(answer, height * (right - left))
    stack.append((left, count))

print(answer)
