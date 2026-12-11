import sys

input = sys.stdin.readline

n, q = map(int, input().split())
s = input().strip()

prefix = [0] * (n + 1)
for i in range(1, n):
    prefix[i + 1] = prefix[i] + (s[i - 1] == "A" and s[i] == "C")

answers = []
for _ in range(q):
    left, right = map(int, input().split())
    answers.append(str(prefix[right] - prefix[left]))
print("\n".join(answers))
