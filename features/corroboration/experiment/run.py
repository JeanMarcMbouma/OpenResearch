"""Enumerate a finite one-failure model and compare two decision rules."""
from collections import Counter
from dataclasses import replace
from itertools import combinations, permutations, product
import secrets

from evidence import Encounter, Scope, assess


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def enumerate_worlds():
    causes = "ABC"
    sets = tuple(frozenset(s) for size in (1, 2, 3)
                 for s in combinations(causes, size))
    counts = Counter()
    for config in product(sets, repeat=3):
        paths = dict(enumerate(config))
        for truth, failure in product(("absent", "seen"), (None, *causes)):
            possibilities = [
                ("missing", "seen", "absent") if failure in path else ("missing", truth)
                for path in config
            ]
            for reports in product(*possibilities):
                counts[truth] += 1
                baseline = reports.count("seen") >= 2 and "absent" not in reports
                decision = assess(paths, enumerate(reports)) == "supported"
                if baseline:
                    counts[truth, "two matches"] += 1
                if decision:
                    counts[truth, "cause check"] += 1
                    check(truth == "seen" and baseline, (config, failure, reports))
    print("Event | cases | two matches accepted | cause check accepted")
    for truth in ("absent", "seen"):
        check(counts[truth] == 20240, "incomplete enumeration")
        print(truth, counts[truth], counts[truth, "two matches"],
              counts[truth, "cause check"], sep=" | ")
    check(0 < counts["seen", "cause check"] < counts["seen", "two matches"], "tradeoff")
    check(counts["absent", "two matches"] > 0, "shared failures not exercised")


def experiment():
    scope = Scope(secrets.token_hex(16), ("blue-mug", "quote-GBP", 1, 60),
                  "stall-left", secrets.token_hex(16))
    distinct = {"a": {"X"}, "b": {"Y"}, "unknown": None}
    triangle = {"a": set("XY"), "b": set("YZ"), "c": set("XZ")}
    copies = {i: {"one feed", i} for i in range(100)}
    def run(label, condition):
        check(condition, label)
        print("PASS", label)

    def fresh():
        return Encounter(scope, distinct.copy(), bound_justified=True)

    def pair():
        e = fresh()
        for source in ("a", "b"):
            e.observe(10, scope, source, "seen")
        return e

    def empty(e):
        return e.scope is None and not e.paths and not e.observations and e.until == 0

    e = Encounter(scope, distinct)
    e.observe(1, scope, "a", "seen")
    e.observe(2, scope, "b", "seen")
    run("unjustified failure bound blocks by default", e.status(3) == "unresolved"
        and not e.choose(4, scope, offer_matches=True, consent=True))
    e = pair()
    e.bound_justified = False
    run("losing the bound retracts support", e.status(11) == "unresolved")
    e = Encounter(scope, triangle, bound_justified=True)
    steps = [e.observe(10, scope, source, "seen") for source in triangle]
    run("overlapping pairs need a third view", steps == ["unresolved", "unresolved", "supported"])
    run("100 mirrors still share one feed", assess(copies, ((i, "seen") for i in copies))
        == "unresolved")
    reports = [("a", "seen"), ("b", "seen"), ("a", "seen"), ("a", "absent")]
    run("all orderings of matches, repeat and contradiction stop",
        all(assess(distinct, seq) == "stop" for seq in permutations(reports)))
    e = fresh()
    for _ in range(100):
        e.observe(10, scope, "a", "seen")
    run("duplicate reports collapse", len(e.observations) == 1 and e.status(10) == "unresolved")
    run("unknown dependencies add no support", e.observe(10, scope, "unknown", "seen")
        == "unresolved")
    for i in range(100):
        e.observe(10, scope, str(i), "seen")
    run("100 unselected aliases add no support", e.status(10) == "unresolved")
    e = pair()
    run("unselected chatter cannot veto", e.observe(10, scope, "stranger", "absent")
        == "supported")
    run("missing view is not a contradiction", e.observe(10, scope, "a", "missing")
        == "supported")
    e.paths.update({"a": {"X", "map"}, "b": {"Y", "map"}})
    run("new shared map retracts support", e.status(11) == "unresolved")
    e = pair()
    run("selected contradiction blocks", e.observe(11, scope, "a", "absent") == "stop"
        and not e.choose(12, scope, offer_matches=True, consent=True) and empty(e))
    for field, value in [("attempt", "old"), ("agreement", ("different",)),
                         ("display", "stall-right"), ("marker", "other")]:
        e = fresh()
        e.observe(1, scope, "a", "seen")
        changed = replace(scope, **{field: value})
        run("reject mismatched " + field, e.observe(2, changed, "b", "seen") == "unresolved"
            and not pair().choose(11, changed, offer_matches=True, consent=True))
    e = pair()
    run("cutoff and cleanup", e.status(29) == "supported" and e.status(30) == "closed" and empty(e))
    run("clock reversal closes", pair().status(9) == "closed")
    for offer, consent in product((True, False), repeat=2):
        e = pair()
        result = e.choose(11, scope, offer_matches=offer, consent=consent)
        run(f"offer={offer} consent={consent}", result == (offer and consent) and empty(e)
            and not e.choose(11, scope, offer_matches=True, consent=True))
    e = pair()
    e.end()
    run("withdrawal clears and cannot reopen", empty(e)
        and e.observe(11, scope, "a", "seen") == "closed")
    other = replace(scope, attempt=secrets.token_hex(16), marker=secrets.token_hex(16))
    run("no inherited support", Encounter(other, distinct).observe(1, scope, "a", "seen")
        == "unconfirmed")

    # Two views of the same input. Truth and actual upstream control stay outside assess().
    data = (("a", "seen"), ("b", "seen"))
    for label, actual, failed in [
        ("hidden common operator", {"a": {"H"}, "b": {"H"}}, {"H"}),
        ("two simultaneous failures", distinct, {"X", "Y"})
    ]:
        blank_reports = tuple((s, "seen" if actual[s] & failed else "absent") for s in "ab")
        check(blank_reports == data and assess(distinct, blank_reports) == "supported", label)
        print("LIMIT", label, "| blank display accepted")
    check(assess({"a": {"H"}, "b": {"H"}}, data) == "unresolved", "known shared cause")


def privacy_example():
    # Artificial population. Each attribute alone matches exactly four candidates.
    people = set(product((0, 1), repeat=3))
    remaining = people.copy()
    sizes = [len(remaining)]
    for i in range(3):
        matching = {p for p in people if p[i] == 0}
        check(len(matching) == 4, "marginal")
        remaining &= matching
        sizes.append(len(remaining))
    check(sizes == [8, 4, 2, 1], "intersection")
    print("Synthetic candidate counts after joining clues", sizes)


if __name__ == "__main__":
    enumerate_worlds()
    experiment()
    privacy_example()
