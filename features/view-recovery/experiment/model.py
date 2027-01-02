"""Independent bounded state search for a single position. No signatures or network."""
from itertools import combinations, product

HONEST = range(3)
PAIRS = tuple(combinations(HONEST, 2))


def available(history, held, ignore_proofs):
    # A report quorum has at least two honest members. The fourth (faulty)
    # member can present any genuine earlier proof, or omit what it knows.
    if ignore_proofs:
        return {1, 2}
    choices = set()
    for a, b in PAIRS:
        for other in [0] + [v for v, cmd in enumerate(history) if cmd]:
            highest = max(held[a], held[b], other)
            if highest:
                choices.add(history[highest])
            else:
                choices.update((1, 2))
    return choices


def explore(depth, ignore_proofs=False):
    # history[view] = 0 (none), 1 (stop) or 2 (use). View 0 is a sentinel.
    states = {((0,), (0, 0, 0), 0)}
    edges = 0
    for view in range(1, depth + 1):
        following = set()
        for history, held, final in states:
            following.add((history + (0,), held, final))
            edges += 1
            for choice in available(history, held, ignore_proofs):
                # A unique preparation may reach any subset of the honest
                # committers. Two of them plus the liar can finalise privately.
                for receive in product((0, 1), repeat=3):
                    updated = tuple(view if receive[i] else held[i] for i in HONEST)
                    decided = final | (choice if sum(receive) >= 2 else 0)
                    if decided == 3:
                        return view, edges, True
                    following.add((history + (choice,), updated, decided))
                    edges += 1
        states = following
    return len(states), edges, False


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    depth = 5
    states, edges, conflict = explore(depth)
    assert not conflict
    print(f"PASS {depth} views | {states} distinct end states | {edges} transitions | no fork")
    first, _, conflict = explore(depth, ignore_proofs=True)
    assert conflict and first == 2
    print("CONTROL ignoring earlier evidence | conflicting decisions possible in two views")
    print("BOUND two commands, three honest seats and one liar | no timing or delivery claim")
