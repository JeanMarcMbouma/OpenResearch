"""Finite first-divergence model, independent of the signing implementation."""
from itertools import combinations, product


def pairs(old, new, threshold, faulty):
    for a, b in product(combinations(old, threshold), combinations(new, threshold)):
        yield not (set(a) & set(b) - set(faulty))


def explore(n, q, fault_count):
    # An honest seat can back at most one of four commands or withhold.
    # Each faulty seat can send any subset, even to separate observers.
    honest = (0, 1, 2, 4, 8)
    choices = [range(16)] * fault_count + [honest] * (n - fault_count)
    total = forks = stalled = 0
    for votes in product(*choices):
        winners = sum(sum(bool(v & bit) for v in votes) >= q for bit in honest[1:])
        total += 1
        forks += winners > 1
        stalled += winners == 0
    return total, forks, stalled


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Use assertions")
    for old, new, q, bad in (("ABC","ABC",2,"A"), ("ABCD","ABCD",3,"A"),
                             ("ABCD","ABCE",3,"A"), ("ABCD","ABCD",3,"AB")):
        failures = list(pairs(old, new, q, bad))
        print(old, new, "faults", bad, "| pairs with no honest overlap", sum(failures), "/", len(failures))
        assert (sum(failures) == 0) == (old == new == "ABCD" and bad == "A")
    for n, q, f in ((3,2,1), (4,3,1), (4,3,2)):
        total, forks, stalled = explore(n, q, f)
        print(f"{q}/{n} | {f} faulty | {total} assignments | {forks} conflicting | {stalled} no decision")
        assert (forks == 0) == (n == 4 and f == 1)
