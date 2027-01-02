"""Independent one-position model. No service imports or RPC plumbing."""
from itertools import combinations, permutations, product


def choices(order, paths, adopt):
    # Two proposers use fixed ballots 1 and 2. Each contacts an ordered pair in
    # prepare, then an independently selected ordered pair in accept.
    promise = [0]*3
    accepted = [(0,None)]*3
    replies = [[],[]]
    value = ['use','stop']
    yes = [0,0]
    selected = set()
    step = [0,0]
    for proposer in order:
        j = step[proposer]
        step[proposer] += 1
        voter = paths[proposer][j]
        ballot = proposer+1
        if promise[voter]>ballot:
            continue
        if j<2:
            promise[voter]=ballot
            replies[proposer].append(accepted[voter])
            if adopt and len(replies[proposer])==2:
                prior,old = max(replies[proposer])
                if prior:
                    value[proposer]=old
        elif len(replies[proposer])==2:
            promise[voter]=ballot
            accepted[voter]=(ballot,value[proposer])
            yes[proposer]+=1
            if yes[proposer]==2:
                selected.add(value[proposer])
    return selected


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    pairs = list(permutations(range(3),2))
    paths = [a+b for a,b in product(pairs,repeat=2)]
    schedules = [tuple(int(i in positions) for i in range(8))
                 for positions in combinations(range(8),4)]
    conflicts = unsafe = total = use = stop = 0
    for order,left,right in product(schedules,paths,paths):
        chosen = choices(order,(left,right),True)
        conflicts += len(chosen)>1
        use += 'use' in chosen
        stop += 'stop' in chosen
        unsafe += len(choices(order,(left,right),False))>1
        total+=1
    assert total==90720 and conflicts==0 and use>0 and stop>0 and unsafe>0
    print('MODEL',total,'two-ballot schedules |',conflicts,'conflicts |',use,'use |',stop,'stop')
    print('CONTROL ignoring prior accepted values |',unsafe,'conflicting schedules')
