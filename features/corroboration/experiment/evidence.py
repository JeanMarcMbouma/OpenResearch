"""A decision about one event. Only the verifier supplies the cause map."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Scope:
    attempt: str
    agreement: tuple
    display: str
    marker: str


def assess(paths, reports):
    """Return a local finding, never a permission. Unknown paths cannot add support."""
    common = None
    conflict = False
    for source, outcome in reports:
        if source not in paths:
            continue
        if outcome == "absent":
            conflict = True  # qualified observation covering the entire event window
        if outcome != "seen":
            continue
        causes = paths[source]
        if not causes:
            continue  # unknown dependencies, not a perfect path
        common = causes if common is None else common & causes
    if conflict:
        return "stop"
    if common is None:
        return "unconfirmed"
    return "supported" if not common else "unresolved"


@dataclass
class Encounter:
    scope: Scope | None
    paths: dict
    bound_justified: bool = False
    until: int = 30
    observations: set = field(default_factory=set)
    last: int = 0

    def end(self):
        self.scope = None
        self.observations.clear()
        self.paths = {}
        self.bound_justified = False
        self.last = self.until = 0

    def status(self, now):
        if self.scope is None or not self.last <= now < self.until:
            self.end()
            return "closed"
        self.last = now
        finding = assess(self.paths, self.observations)
        if finding == "supported" and self.bound_justified is not True:
            return "unresolved"
        return finding

    def observe(self, now, scope, source, result):
        # Privileged local comparator, not a remotely callable endpoint.
        if self.status(now) == "closed":
            return "closed"
        if (scope == self.scope and source in self.paths
                and result in ("seen", "absent")):
            self.observations.add((source, result))
        return self.status(now)

    def choose(self, now, scope, *, offer_matches, consent):
        result = self.status(now)
        eligible = (result == "supported" and scope == self.scope
                    and offer_matches is True and consent is True)
        self.end()
        return eligible  # caller must still verify readiness and enforce the inbox
