"""Untrusted lane. No account argument, imports, callback, storage or bank action."""

GUIDANCE = (
    "End contact. Do not approve, transfer or share codes or documents. "
    "If you acted, contact your bank immediately using details on your card or statement."
)


def dismiss(_untrusted_request):
    # Deliberately do not parse, display, log, compare or resolve the request.
    return GUIDANCE
