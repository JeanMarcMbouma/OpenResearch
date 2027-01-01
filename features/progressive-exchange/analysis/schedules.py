"""Exhaustive interruption checks for two equal-length, ordered deliveries."""

from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import comb


def schedules(n):
    """A denotes A handing one piece to B. B denotes the reverse."""
    for positions in combinations(range(2 * n), n):
        order = ["B"] * (2 * n)
        for i in positions:
            order[i] = "A"
        yield "".join(order)


def evaluate(order, n):
    """Measure every prefix. Utilities are integer multiples of 1/(2n)."""
    a = b = peak = 0
    gaps = [0, 0, 0]
    first_debt = None
    exposed = set()
    for i, sender in enumerate(order, 1):
        if sender == "A":
            a += 1
        else:
            b += 1
        peak = max(peak, abs(a - b))
        # A has received b pieces. B has received a pieces.
        utilities = (
            (2 * b, 2 * a),
            (2 * n * (b == n), 2 * n * (a == n)),
            (b if b < n else 2 * n, 2 * a),
        )
        for j, (ua, ub) in enumerate(utilities):
            gaps[j] = max(gaps[j], abs(ua - ub))
            if (ua == 2 * n and a < n) or (ub == 2 * n and b < n):
                exposed.add(j)
                if first_debt is None:
                    first_debt = 2 * n - i
        if i == 2 * n - 1:
            assert (a, b) in ((n, n - 1), (n - 1, n))
            assert all(max(pair) == 2 * n and min(pair) < 2 * n
                       for pair in utilities)
    assert a == b == n and first_debt is not None
    assert gaps[:2] == [2 * peak, 2 * n]
    return peak, first_debt, len(exposed), gaps


def analyse(n):
    counts = Counter()
    debts = Counter()
    exposed = 0
    best = [2 * n] * 3
    balanced = 2 * n
    witness = None
    for order in schedules(n):
        peak, debt, models, gaps = evaluate(order, n)
        counts[peak] += 1
        debts[debt] += 1
        exposed += models == 3
        if witness is None or gaps[2] < best[2]:
            witness = order
        best = [min(x, y) for x, y in zip(best, gaps)]
        if peak == 1:
            balanced = min(balanced, gaps[2])
    total = comb(2 * n, n)
    assert sum(counts.values()) == exposed == total
    assert counts[1] == 2 ** n and counts[n] == 2
    for k in range(1, n + 1):
        assert debts[k] == 2 * comb(2 * n - k - 1, n - 1)
    assert best[:2] == [2, 2 * n]
    # A's last incoming piece causes a jump at a fixed B utility.
    bound = min(max(abs(2 * k - (n - 1)), 2 * n - 2 * k)
                for k in range(n + 1))
    assert best[2] == bound
    assert balanced == max(n - 1, 2)
    fractions = [str(Fraction(x, 2 * n)) for x in best + [balanced]]
    return total, exposed, debts[1], counts, fractions, witness


def main():
    rows = [(n, *analyse(n)) for n in range(1, 9)]
    print(" n   orders   full/owing  first debt=1   orders by peak piece gap (1 to n)")
    for n, total, exposed, one, counts, _, _ in rows:
        histogram = " ".join(str(counts[k]) for k in range(1, n + 1))
        print(f"{n:2} {total:8} {exposed:12} {one:13}   {histogram}")
    print("All", *(f"{sum(row[i] for row in rows):7}" for i in (1, 2, 3)))
    print()
    print("Minimum peak gap in fractions of each person's full benefit")
    print(" n   equal   whole   range   range*  example attaining range minimum")
    for n, _, _, _, _, values, witness in rows:
        print(f"{n:2}" + "".join(f"{x:>8}" for x in values) + "  " + witness)
    print("* Only orders with a peak piece gap of one.")


if __name__ == "__main__":
    main()
