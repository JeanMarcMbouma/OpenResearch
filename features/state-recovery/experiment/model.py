"""Finite witness and freshness checks, independent of the worker implementation."""
from itertools import combinations, permutations, product


def witness_counts():
    seats = set("ABCD")
    groups = [set(group) for group in combinations(sorted(seats), 3)]
    counts = {0: 0, 1: 0, 2: 0, 3: 0}
    for liar, commits, reports in product(seats, groups, groups):
        witnesses = (commits & reports) - {liar}
        counts[len(witnesses)] += 1
    return counts


def freshness():
    # S is a committed stop, Q the fresh request, M its committed marker,
    # I the completed installation. No wall clock or delivery bound assumed.
    cases = []
    for schedule in permutations("SQMI"):
        stop, start, marker, install = map(schedule.index, "SQMI")
        if start < marker < install:
            in_archive = stop < marker
            stopped_at_install = stop < install
            assert stop >= start or in_archive
            if in_archive != stopped_at_install:
                assert marker < stop < install
            cases.append(("".join(schedule), in_archive, stopped_at_install))
    return cases


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    counts = witness_counts()
    assert sum(counts.values()) == 64 and counts[0] == 0
    print("PASS 64 choices of faulty seat, commit group and report group")
    print("Honest overlap frequencies", counts)
    cases = freshness()
    assert len(cases) == 4
    for trace, saved, live in cases:
        print(trace, "| stop in archive", saved, "| stopped by installation", live)
    assert sum(saved != live for _, saved, live in cases) == 1
    print("BOUND assumes one ordered chain | schedules are not probabilities")
