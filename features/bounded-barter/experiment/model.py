"""Exhaustive small local model. Every prefix may end with the other party quitting."""
from collections import deque
from itertools import product


def check(value, message):
    if not value:
        raise RuntimeError(message)


def explore():
    total_states = total_edges = 0
    for roles, gross, advance in product(product((0, 1), repeat=2), range(4), range(2)):
        root = ((0, 0, False), (0, 0, False))
        visited = {root}
        queue = deque([root])
        while queue:
            state = queue.popleft()
            sent = sum(r[0] for r in state)
            lead = sum(max(0, a - b) for a, b, _ in state)
            check(sent <= gross and lead <= advance, "account")
            for i, event in product(range(2), ("release", "keep", "stop", "restart", "duplicate")):
                a, b, closed = state[i]
                check(a - b in (roles[i] - 1, roles[i]), "turn")
                new = state[i]
                if not closed:
                    if event == "stop":
                        new = (a, b, True)
                    if event == "release" and a - b < roles[i] and sent < gross:
                        other = state[1-i]
                        if max(0, a+1-b) + max(0, other[0]-other[1]) <= advance:
                            new = (a+1, b, False)
                    if event == "keep" and a - b == roles[i]:
                        new = (a, b+1, False)
                candidate = list(state)
                candidate[i] = new
                candidate = tuple(candidate)
                check(new[0] >= a and new[1] >= b, "automatic refund")
                if closed or event in ("restart", "duplicate"):
                    check(candidate == state, "changed after stop or replay")
                if candidate not in visited:
                    visited.add(candidate)
                    queue.append(candidate)
                total_edges += 1
        total_states += len(visited)
    print("32 two-encounter configurations | states", total_states, "| transitions", total_edges)
