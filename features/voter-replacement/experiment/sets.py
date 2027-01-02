"""Small independent membership calculation. No cryptographic or network simulation."""
from itertools import combinations, product


def subsets(members, count):
    return [set(s) for s in combinations(members,count)]


def conflicting_pairs(members, threshold, dishonest):
    groups = subsets(members,threshold)
    return [(x,y) for x,y in combinations(groups,2) if not (x & y)-dishonest]


def run():
    # A member in the intersection must remember the prior decision and refuse
    # a conflicting one. A dishonest signer may approve both, so cannot be counted.
    assert len(conflicting_pairs('ABC',2,set()))==0
    assert len(conflicting_pairs('ABC',2,{'C'}))==1
    assert len(conflicting_pairs('ABCF',3,{'C'}))==0
    print('INTERSECTION 2 of 3 | one conflicting pair possible if C supports both choices')
    print('INTERSECTION 3 of 4 | each pair shares an honest signer with at most one dishonest')
    # Look at all old and new pairs independently. A guard prevents old voting only.
    old, new = subsets('ABC',2), subsets('ABD',2)
    assert len([(x,y) for x,y in product(old,new) if x.isdisjoint(y)])==2
    print('CONTROL 2 of 9 old/new pairings are disjoint without a handover')
    for durable in (set(),{'A'},{'B'},{'A','B'}):
        available = [q for q in old if not q & durable]
        assert len(available)=={0:3,1:1,2:0}[len(durable)]
    print('FENCE old majorities left after zero, one or both continuing members seal: 3, 1, 0')
    # Every subset of the four retirement markers on A and B. A marker in either
    # journal of a member keeps that member out of the old configuration.
    bad = []
    for a1,a2,b1,b2 in product((False,True),repeat=4):
        sealed = {n for n,ok in [('A',a1 or a2),('B',b1 or b2)] if ok}
        if any(not q & sealed for q in old):
            bad.append((a1,a2,b1,b2))
    assert len(bad)==7
    print('ROLLBACK 7 of 16 marker patterns permit an old majority | all lose both markers on A or B')
    # The entrant is fixed by the two retained signers. Only equal endorsements count.
    choices = ('D','E',None)
    outcomes = [(a,b) for a,b in product(choices,repeat=2) if a==b and a is not None]
    assert outcomes==[('D','D'),('E','E')]
    print('CHOICE 2 of 9 approval patterns admit a successor | 7 block | none admit both')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    run()
