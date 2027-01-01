"""Explore every reachable state in a small discrete time model."""
from collections import deque
from inbox import State, step


def check(condition, label):
    if not condition:
        raise RuntimeError(label)


def explore():
    # Seconds are absolute. Include just before and at the deadlines.
    ticks = (0, 1, 59, 60, 61, 299, 300, 359)
    events = (("allow", None), ("quote", 1), ("quote", 1250), ("quote", 999999),
              ("quote", 0), ("quote", 1000000), ("quote", True), ("stop", None),
              ("restart", None), ("status", None), ("report", None), ("silence", None))
    start = (State(), 0, None, 0)
    pending = deque([start])
    visited = {start}
    edges = 0
    outcomes = set()
    while pending:
        s, i, opened, records = pending.popleft()
        outcomes.add(s.phase)
        for event, arg in events + (("advance", None), ("lost clock", None)):
            j = min(i + 1, len(ticks) - 1) if event == "advance" else i
            now = None if event == "lost clock" else ticks[j]
            inert = event in ("status", "report", "silence")
            new = s if inert else step(s, event, now, arg)
            began = opened
            count = records
            if s.phase not in ("waiting", "open") or inert:
                check(new == s, "terminal or inert input changed state")
            elif now is None:
                check(new.phase == "unknown", "lost clock")
            elif now >= s.deadline:
                check(new.phase == "expired", "deadline")
            elif event == "stop" or (event == "restart" and opened is None):
                check(new.phase == "closed", "stop")
            elif event == "allow" and opened is None:
                began = now
                check(new.phase == "open", "permission")
            elif (event == "quote" and opened is not None and type(arg) is int
                  and 0 < arg < 1000000):
                check(opened <= now < opened + 60 and new.price == arg, "scope")
                check(new.phase == "recorded", "receipt")
                count += 1
            else:
                check(new.phase == s.phase, "unexpected transition")
            check(count <= 1 and (new.price is not None) == (count == 1), "one price")
            if new.phase == "open":
                check(began is not None and new.deadline == began + 60, "deadline extended")
            candidate = (new, j, began, count)
            edges += 1
            if candidate not in visited:
                visited.add(candidate)
                pending.append(candidate)
    check(outcomes == {"waiting", "open", "closed", "expired", "unknown", "recorded"},
          "coverage")
    print("Reachable model states", len(visited), "| transitions", edges,
          "| inbox outcomes", len(outcomes))
