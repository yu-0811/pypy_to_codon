"""Additional cases with independently known answers for the benchmark tasks."""

from itertools import product
from math import comb, factorial


MOD = 1_000_000_007


def long_prefix_queries():
    n = 100_000
    return f"{n} {n}\n" + "AC" * (n // 2) + "\n" + f"1 {n}\n" * n, f"{n // 2}\n" * n


def open_grid():
    wall = "#" * 500 + "\n"
    row = "#" + "." * 498 + "#\n"
    grid = wall + row * 498 + wall
    path = "LR" * 250
    return f"500 500 500\n{path}\n{grid}", f"{498 * 497}\n"


def layered_graph():
    layers = [(1,), *(tuple(range(2 * i, 2 * i + 2)) for i in range(1, 36)), (72,)]
    edges = [f"{a} {b}\n" for left, right in zip(layers, layers[1:]) for a, b in product(left, right)]
    return f"72 {len(edges)}\n" + "".join(edges), f"{pow(2, 35, MOD)}\n"


def long_dag():
    n = 100_000
    edges = "".join(f"{i} {i + 1}\n" for i in range(1, n))
    return f"{n} {n - 1}\n{edges}", f"{n - 1}\n"


def rename_cycle():
    names = ["".join(letters) for letters in product("abcdefghijklmnop", repeat=3)]
    edges = "".join(f"{first} {second}\n" for first, second in zip(names, names[1:] + names[:1]))
    return f"{len(names)}\n{edges}", "No\n"


def large_pair_sum():
    n, value = 200_000, 10**9
    return f"{n}\n" + (f"{value} " * n).rstrip() + "\n", f"{comb(n, 2) * value**2 % MOD}\n"


def quotient_paths():
    n = 10**18
    answer = 0
    two = 1
    i = 0
    # Count the ordered paths to each product of divisors, then its exits to zero.
    while two <= n:
        divisor = two
        j = 0
        while divisor <= n:
            answer += comb(i + j, i) * ((divisor * 2 > n) + (divisor * 3 > n))
            divisor *= 3
            j += 1
        two *= 2
        i += 1
    return f"{n}\n", f"{answer}\n"


def long_xor_chain():
    n = 200_000
    return f"{n} 0\n" + "3 1\n" * n, "1\n1\n0\n0\n" * (n // 4)


BOUNDARIES = {
    "abc086_a": lambda: ("9999 9999\n", "Odd\n"),
    "abc085_b": lambda: ("100\n" + "1\n100\n" * 50, "2\n"),
    "abc088_b": lambda: ("1\n100\n", "100\n"),
    "abc122_c": long_prefix_queries,
    "abc341_c": open_grid,
    "abc363_c": lambda: ("10 2\nabcdefghij\n", f"{factorial(10)}\n"),
    "abc189_c": lambda: ("10000\n" + ("100000 " * 10_000).rstrip() + "\n", "1000000000\n"),
    "abc007_3": lambda: ("5 5\n2 2\n4 4\n#####\n#...#\n#.#.#\n#...#\n#####\n", "4\n"),
    "abc211_d": layered_graph,
    "abc305_e": lambda: ("6 3 2\n1 2\n2 3\n3 4\n1 1\n4 1\n", "4\n1 2 3 4\n"),
    "abc328_e": lambda: ("3 3 10\n1 2 7\n1 3 4\n2 3 5\n", "1\n"),
    "dp_g": long_dag,
    "abc285_d": rename_cycle,
    "abc370_d": lambda: ("1 400000 200000\n" + "1 200000\n" * 200_000, "1\n"),
    "abc177_c": large_pair_sum,
    "abc215_d": lambda: ("3 10\n1 1 1\n", "10\n" + "".join(f"{i}\n" for i in range(1, 11))),
    "abc234_e": lambda: (f"{10**17}\n", "111111111111111111\n"),
    "abc275_d": quotient_paths,
    "abc300_e": lambda: (f"{5**25}\n", f"{pow(5, -25, 998244353)}\n"),
    "abc349_d": lambda: (f"0 {1 << 60}\n", f"1\n0 {1 << 60}\n"),
    "abc261_e": long_xor_chain,
}
