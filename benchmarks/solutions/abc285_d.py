import sys


def main():
    input = sys.stdin.readline
    n = int(input())
    occupied = set()
    previous = {}
    for _ in range(n):
        old, new = input().split()
        occupied.add(old)
        previous[new] = old

    changed = 0
    for target in previous:
        if target in occupied:
            continue
        while target in previous:
            target = previous[target]
            changed += 1

    print("Yes" if changed == n else "No")


main()
