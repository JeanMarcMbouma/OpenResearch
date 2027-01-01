"""A lab worker receives just the current input(s) for its assigned view(s)."""
import json
import sys

for line in sys.stdin:
    samples = json.loads(line)
    print(json.dumps(["dark" if covered else token for covered, token in samples]), flush=True)
