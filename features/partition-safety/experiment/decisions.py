"""Deterministic, reduced CASE-STATUS/1 model. No identities or protected replies in the log."""
import re
from uuid import uuid4

UNAVAILABLE = 'UNAVAILABLE\n'
REQUEST = re.compile(r'CCS/0\.1 CASE-STATUS/1 (C-[0-9]{4})\n')
# Local, trusted fixture. Bindings refer to test channels and scoped aliases only.
BOUND = {
    'b1': ('d1','C-0001','g1'), 'b4': ('d4','C-0001','g4'),
    'b2': ('d2','C-0002','g2'), 'b3': ('d3','C-0001','g3')
}
PRIVATE = {'g1':'IN_REVIEW', 'g4':'IN_REVIEW', 'g2':'DECIDED', 'g3':'RECEIVED'}
ACCOUNT = {'g1':'p1','g4':'p1','g2':'p2','g3':'p3'}


def initial():
    return dict(grants={g:'active' for g in ACCOUNT}, budget={'p1':1,'p2':1,'p3':1},
                frozen=False, generation=3, owner='p1', revision=5,
                destination='d1', policy=7, events=[])


def command(req):
    """Private gateway precheck. The harness supplies the established binding."""
    op = req['op']
    if op in ('use','stop'):
        alias = req.get('binding','b1')
        bound = BOUND.get(alias)
        if not bound or req.get('channel','d1') != bound[0]:
            return None
        grant = bound[2]
        if op == 'use':
            frame = req.get('frame','CCS/0.1 CASE-STATUS/1 C-0001\n')
            m = REQUEST.fullmatch(frame) if type(frame) is str and len(frame)==29 else None
            if not m or m[1]!=bound[1]:
                return None
        elif req.get('grant','g1') != grant:
            return None
    elif op in ('barrier','freeze','recover','revision','owner','destination','policy'):
        grant = None  # Trusted fixture controls only.
    else:
        return None
    return dict(op=op, grant=grant, attempt=uuid4().hex)


def apply(state, cmd):
    """Run in order, including on recovery. Return a private Boolean, never emit data."""
    op, g = cmd['op'], cmd['grant']
    if op=='barrier':
        return True
    if op in ('freeze','recover'):
        expected = 3 if op=='freeze' else 4
        if state['generation'] != expected:
            return False
        state['generation'] += 1
        state['frozen'] = op=='freeze'
        return True
    if op in ('policy','revision','owner','destination'):
        state[op] = dict(policy=8, revision=6, owner='p2', destination='d9')[op]
        return True
    if op not in ('use','stop') or g not in ACCOUNT or state['grants'][g]!='active':
        return False
    p = ACCOUNT[g]
    if p=='p1' and (state['generation']!=3 or state['frozen']):
        return False
    if g=='g1' and state['destination']!='d1':
        return False
    if op=='stop':
        state['grants'][g]='stopped'
    else:
        if state['policy']!=7 or state['budget'][p]<=0:
            return False
        if p=='p1' and (state['revision']!=5 or state['owner']!='p1'):
            return False
        state['budget'][p]-=1
        state['grants'][g]='used'
    state['events'].append([cmd['attempt'],op,g])
    return True


def replay(values):
    result = initial()
    for v in values:
        apply(result,v['cmd'])
    return result
