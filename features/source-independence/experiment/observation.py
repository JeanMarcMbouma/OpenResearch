"""Local comparison only. Test outcomes are deliberately separate from permissions."""
from dataclasses import dataclass, field

# This is the fixed *diagnostic* order. Masking both is a negative control.
STEPS = ("same", "different", "cover A", "cover B", "cover both", "restore")
LIMITED = "different lens responses on the chosen display"
UNKNOWN = "source relationship unknown"


def compare(value, target, neighbour):
    if value is None:
        return "gap"
    if value == "dark":
        return "dark"
    if value == target:
        return "target"
    if value == neighbour:
        return "neighbour"
    return "stale or unexpected"


def matches_pair(rows):
    """Check a whole run. Either assignment of lenses to the two outputs is valid."""
    bright = ("target", "target")
    return (len(rows) == len(STEPS) and rows[0] == rows[1] == rows[5] == bright
            and rows[4] == ("dark", "dark")
            and rows[2] in (("target", "dark"), ("dark", "target"))
            and rows[3] == rows[2][::-1])


@dataclass
class Trial:
    attempt: str | None
    # Only the local test fixture may supply this condition. Remote feeds lack it.
    direct_control: bool = False
    rows: list = field(default_factory=list)

    def clear(self):
        self.attempt = None
        self.rows.clear()
        self.direct_control = False

    def record(self, attempt, step, target, neighbour, outputs):
        i = len(self.rows)
        if (self.attempt is None or attempt != self.attempt or i >= len(STEPS)
                or step != STEPS[i] or len(outputs) != 2
                or (target == neighbour) != (step == "same")):
            self.clear()
            return
        self.rows.append(tuple(compare(v, target, neighbour) for v in outputs))

    def finish(self):
        result = LIMITED if self.direct_control is True and matches_pair(self.rows) else UNKNOWN
        self.clear()
        return result
