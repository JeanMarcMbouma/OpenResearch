"""Compare identical inputs with one reader process versus two. Offline fixtures only."""
import json
import secrets
import subprocess
import sys
from collections import Counter
from contextlib import ExitStack
from itertools import product
from pathlib import Path

from observation import LIMITED, STEPS, UNKNOWN, Trial, compare, matches_pair

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "corroboration" / "experiment"))
from evidence import Encounter, Scope  # noqa: E402


def check(value, message):
    if not value:
        raise RuntimeError(message)


def token():
    return secrets.token_hex(16)


def layouts():
    # A lens can see only one display. Unused lenses have no assigned target.
    choices = list(product("AB", ("target", "neighbour")))
    return [(a, b) for a, b in product(choices, repeat=2) if a[0] != b[0] or a == b]


def markers():
    rounds = []
    for step in STEPS:
        left = token()
        right = left if step == "same" else token()
        rounds.append((step, left, right))
    check(len({m for _, a, b in rounds for m in (a, b)}) == 11, "reused marker")
    return rounds


def read(worker, samples):
    print(json.dumps(samples), file=worker.stdin, flush=True)
    return json.loads(worker.stdout.readline())


def capture(layout, rounds, workers):
    trace = []
    for step, target, neighbour in rounds:
        blocked = {"cover A": "A", "cover B": "B", "cover both": "AB"}.get(step, "")
        samples = [(lens in blocked, target if display == "target" else neighbour)
                   for lens, display in layout]
        if len(workers) == 1:
            outputs = read(workers[0], samples)
        else:
            outputs = [read(w, [s])[0] for w, s in zip(workers, samples)]
        trace.append(tuple(outputs))
    return tuple(trace)


def verify(rounds, trace, local=False):
    label = token()
    trial = Trial(label, direct_control=local)
    for (step, a, b), values in zip(rounds, trace):
        trial.record(label, step, a, b, values)
    result = trial.finish()
    check(not trial.rows and trial.attempt is None and not trial.direct_control, "cleanup")
    check(trial.finish() == UNKNOWN, "reuse")
    return result


def unlabelled(rows):
    # Compare the pattern under both orderings of views and both lens names.
    options = []
    for swap_lens, swap_view in product((False, True), repeat=2):
        r = list(rows)
        if swap_lens:
            r[2], r[3] = r[3], r[2]
        options.append(tuple(row[::-1] if swap_view else row for row in r))
    return min(options)


def check_quote_boundary():
    # Keep distinct lens behaviour separate from complete dependency knowledge.
    for finding in (LIMITED, UNKNOWN):
        for bound in (False, True):
            scope = Scope(token(), ("blue-mug", "quote-GBP", 1, 60), "selected", token())
            # A second local conclusion still cannot exclude a common editor.
            paths = ({"left": {"A", "possible editor"}, "right": {"B", "possible editor"}}
                     if finding == LIMITED else {"left": None, "right": None})
            e = Encounter(scope, paths, bound_justified=bound)
            for view in paths:
                e.observe(1, scope, view, "seen")
            check(not e.choose(2, scope, offer_matches=True, consent=True), finding)
    print("Phase 12 withheld opening in all four cases with an unresolved dependency")


def tests(workers):
    patterns = []
    local_count = remote_count = equal_count = mutations = 0
    for layout in layouts():
        rounds = markers()
        # Pairing reuses the SAME synthetic stimulus in two counterfactual runs.
        one = capture(layout, rounds, workers[:1])
        two = capture(layout, rounds, workers[1:])
        check(one == two, "different outputs")
        equal_count += 1
        expected = (layout[0][0] != layout[1][0]
                    and all(display == "target" for _, display in layout))
        for trace in (one, two):
            local = verify(rounds, trace, local=True)
            remote = verify(rounds, trace)
            check((local == LIMITED) == expected and remote == UNKNOWN, "wrong decision")
            local_count += local == LIMITED
            remote_count += remote == LIMITED
        rows = tuple(tuple(compare(v, a, b) for v in row)
                     for (_, a, b), row in zip(rounds, one))
        # A fresh attempt with rotated view and shutter labels.
        rotated = tuple(("A" if lens == "B" else "B", d) for lens, d in layout[::-1])
        fresh = markers()
        repeat = capture(rotated, fresh, workers[:1])
        normal = tuple(tuple(compare(v, a, b) for v in row)
                       for (_, a, b), row in zip(fresh, repeat))
        check(unlabelled(rows) == unlabelled(normal), "label rotation")
        patterns.append(rows)
        if expected:
            for i, j in product(range(len(STEPS)), range(2)):
                for replacement in (None, "dark", "old", rounds[i][1], rounds[i][2]):
                    if replacement == one[i][j]:
                        continue
                    changed = [list(r) for r in one]
                    changed[i][j] = replacement
                    check(verify(rounds, changed, local=True) == UNKNOWN, "accepted changed trace")
                    mutations += 1
            # A remote script can answer each public cue with no cameras at all.
            scripted = tuple((("dark" if step in ("cover A", "cover both") else a),
                              ("dark" if step in ("cover B", "cover both") else a))
                             for step, a, _ in rounds)
            check(scripted in (one, tuple(r[::-1] for r in one)), "different simulated cue")
            check(verify(rounds, scripted) == UNKNOWN, "remote script accepted")
            check(verify(rounds, scripted, local=True) == LIMITED, "false assumption limit")
    check((equal_count, local_count, remote_count) == (12, 4, 0), "counts")
    print("Layouts: 12 | reader arrangements per layout: 2 | paired traces identical: 12/12")
    counts = [len({r[:i] for r in patterns}) for i in range(1, 7)]
    check(counts == [1, 4, 12, 12, 12, 12], "pattern counts")
    print("Distinct response patterns after each step:", counts)
    print("Same unlabelled pattern after rotating both label pairs: 12/12")
    print("Limited lens finding with local control: 4/24 | remote alone: 0/24")
    check(mutations == 92, "mutation count")
    print("Changed readings withheld:", mutations)
    print("LIMIT A camera-free script passes if falsely treated as locally controlled")
    privacy = {
        "no disclosure": [None] * len(patterns),
        "limited finding only": [matches_pair(p) for p in patterns],
        "pattern without labels": [unlabelled(p) for p in patterns],
        "full normalised pattern": patterns,
    }
    expected_sizes = [[12], [2, 10], [2, 2, 2, 2, 4], [1] * 12]
    for (label, data), expected in zip(privacy.items(), expected_sizes):
        sizes = sorted(Counter(data).values())
        check(sizes == expected, label)
        print("Compatible layouts by output |", label, "|", sizes)
    check_quote_boundary()


def guards():
    label = token()
    rounds = markers()
    trace = [("dark" if s in ("cover A", "cover both") else a,
              "dark" if s in ("cover B", "cover both") else a) for s, a, _ in rounds]
    check(verify(rounds, trace[:-1], True) == UNKNOWN, "partial")
    check(verify(rounds, [trace[0]] * 6, True) == UNKNOWN, "frozen")
    for fault in ("old attempt", "out of order", "extra", "withdrawal", "control lost"):
        t = Trial(label, direct_control=True)
        for i, ((step, a, b), row) in enumerate(zip(rounds, trace)):
            if i == 2 and fault == "withdrawal":
                t.clear()
            if i == 2 and fault == "control lost":
                t.direct_control = False
            t.record("old" if i == 2 and fault == "old attempt" else label,
                     "restore" if i == 2 and fault == "out of order" else step, a, b, row)
        if fault == "extra":
            t.record(label, "restore", a, b, row)
        check(t.finish() == UNKNOWN and t.attempt is None and not t.rows, fault)
    print("Seven lifecycle and stale-input checks withheld the finding")


if __name__ == "__main__":
    with ExitStack() as stack:
        readers = [stack.enter_context(subprocess.Popen(
            [sys.executable, "-B", str(Path(__file__).with_name("reader.py"))],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8"))
            for _ in range(3)]
        tests(readers)
        guards()
        for proc in readers:
            proc.stdin.close()
            check(proc.wait(timeout=5) == 0, "reader exit")
