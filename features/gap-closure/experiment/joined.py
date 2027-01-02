"""One synthetic protected grant with live external consumption before local commit."""
from pathlib import Path
from tempfile import TemporaryDirectory

import delivery
from compact import anchor, digest, group, hex32, integer, need
from fixture import Lab


def record_service(folder, lab, submit):
    """Trusted channel and binding are fixture inputs. The caller selects only a reference."""
    binding = delivery.BINDING
    proof = delivery.issue(binding)
    pinned = dict(lab.pins)

    def consume(grant, context, frame, event):
        need(grant == "opaque-1" and context == binding and frame == delivery.FRAME)
        # The fresh local event associates the external decision with this operation.
        association = digest(["resource", grant, context, frame.hex(), event])
        cmd, pos, head, votes = submit(association)
        integer(pos, 1)
        hex32(head)
        integer(cmd[2], 1)
        need(cmd == [anchor(pinned), "p", cmd[2], "use", "g1", "d1", "v5", association])
        group(pinned, "ABCD", 3, "live", [cmd, pos, head, "used"], votes)
        return True

    def read(reference):
        if reference != "C-0001":
            return delivery.NO
        return delivery.protected(folder, delivery.FRAME, binding, proof,
                                  lambda: delivery.START, consume)
    return read


def order(lab, association, seats="ABC"):
    event = lab.intent("g1", "use", association=association)
    need(lab.apply(event) == "used")
    return [event[1], lab.state[1], lab.state[2],
            [lab.members[i].receipt(event) for i in seats]]


def joint_rollback():
    with Lab() as lab, TemporaryDirectory() as tmp:
        folder = Path(tmp)
        delivery.seed(folder)
        files = [folder / name for name in ("resource.db", "guard.db")]
        original = [p.read_bytes() for p in files]
        replies = []

        def submit(association):
            latest = order(lab, association)
            replies.append(latest)
            return latest

        read = record_service(folder, lab, submit)
        assert read("C-0001") == b"STATUS IN_REVIEW\n"
        _, cert = lab.checkpoint()
        lab.prune(cert, lab.store(cert))
        lab.restart()
        for p, data in zip(files, original):
            p.write_bytes(data)
        # Replaying the previous approval cannot authorise a new local event.
        stale = record_service(folder, lab, lambda _: replies[0])
        assert stale("C-0001") == delivery.NO
        assert read("C-0001") == delivery.NO
        assert delivery.state(folder) == (2, 0, 0)
        print("PASS both local files rolled back | stale receipt and fresh repeat refused by surviving group")


def blocked():
    for mode in ("stop", "freeze", "two", "lost"):
        with Lab() as lab, TemporaryDirectory() as tmp:
            folder = Path(tmp)
            delivery.seed(folder)
            if mode == "stop":
                lab.apply(lab.intent("g1", "stop"))
            if mode == "freeze":
                lab.apply(lab.change("freeze"))

            def submit(association):
                result = order(lab, association, "AB" if mode == "two" else "ABC")
                if mode == "lost":
                    raise ValueError("test interruption after external consumption")
                return result

            assert record_service(folder, lab, submit)("C-0001") == delivery.NO
            assert delivery.state(folder) == (2, 0, 0)
            if mode in ("lost", "two"):
                assert lab.state[6][0] == "used"
                assert record_service(folder, lab, lambda a: order(lab, a))("C-0001") == delivery.NO
    print("PASS live stop, freeze and missing third signature withhold status")
    print("LIMIT external use may be consumed without a local reply | no automatic second release")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    joint_rollback()
    blocked()
