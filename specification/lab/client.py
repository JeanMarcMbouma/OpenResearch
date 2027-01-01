"""Thin client. The platform supplies one already-bound exchange per call."""
import re


def case_status(reference, exchange):
    if type(reference) is not str or not re.fullmatch(r"C-[0-9]{4}",reference):
        return None
    try:
        data=exchange(b"CCS/0.1 CASE-STATUS/1 "+reference.encode("ascii")+b"\n")
    except Exception:
        return None
    if type(data) is not bytes:
        return None
    return {b"STATUS RECEIVED\n":"RECEIVED",b"STATUS IN_REVIEW\n":"IN_REVIEW",
            b"STATUS DECIDED\n":"DECIDED"}.get(data)
