h, w, n = map(int, input().split())
directions = {"L": -1, "R": 1, "U": -w, "D": w}
moves = [directions[move] for move in input()]
grid = "".join(input() for _ in range(h))

answer = 0
for start, cell in enumerate(grid):
    if cell == "#":
        continue
    position = start
    for move in moves:
        position += move
        if grid[position] == "#":
            break
    else:
        answer += 1

print(answer)
