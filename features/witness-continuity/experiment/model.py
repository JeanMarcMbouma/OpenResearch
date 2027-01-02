"""Enumerate ordered quorum pairs for a fixed faulty set. No probability estimates."""
from itertools import combinations, product


def count(n, q, f):
    quorums = list(map(set, combinations(range(n), q)))
    cases = unsafe = 0
    for faulty in map(set, combinations(range(n), f)):
        for first, second in product(quorums, repeat=2):
            cases += 1
            if not (first & second) - faulty:
                unsafe += 1
    if (unsafe == 0) != (2*q - n > f):
        raise AssertionError("intersection mismatch")
    print(f"{q}/{n} | faulty {f} | {unsafe}/{cases} lack an honest overlap | "
          f"enough other seats {n-f >= q}")


if __name__ == "__main__":
    for row in [(4, 2, 0), (4, 3, 0), (4, 3, 1), (4, 3, 2), (4, 4, 1), (7, 5, 2)]:
        count(*row)
