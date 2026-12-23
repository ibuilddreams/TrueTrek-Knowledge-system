"""The one sentence the pre-Stripe checkout endpoints answer with.

`/enrollments/purchase/`, `/pathways/checkout/` and `/memberships/checkout/`
each grant something outright with no money involved. That was right while the
checkout was a simulation and is a bypass now that it is not, so each view
asks this first and refuses if a real gateway is standing beside it.

Kept in its own module so those three apps import one small thing rather than
`payments.services`, which imports every checkout service in turn — including
theirs.
"""

from common.response import error_response

GATEWAY_REQUIRED_MESSAGE = (
    "Purchases now go through the secure checkout. "
    "Please start again from the Buy button so your payment can be taken."
)


def refuse_if_gateway_enforced():
    """A 402 response when payment is required, otherwise None.

    402 Payment Required is exactly what this is, and it is distinguishable
    from the 403 these endpoints already return for a student whose
    application is still being reviewed — the two mean different things to the
    screen that reads them.
    """
    from .services import gateway_enforced

    if not gateway_enforced():
        return None
    return error_response(message=GATEWAY_REQUIRED_MESSAGE, status_code=402)
