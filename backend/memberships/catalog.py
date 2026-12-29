from decimal import Decimal

from .models import Membership

# Published membership prices, as the client named them. Editing this file is
# how the offer changes — there is no plan table, the same rule
# `pricingPlans.js` followed while these cards were still "Coming soon" — and
# `frontend/src/data/pricingPlans.js` carries the page's copy of these four
# figures so the cards can render before `/memberships/plans/` returns. The
# two must change together: this file is what the card is actually charged,
# so a page quoting one number while this quotes another takes the buyer to
# a Stripe page disagreeing with the card they pressed.
#
# Yearly is no longer a fixed multiple of monthly. Team Access is eleven
# months' price (the client's "one month free"); Personal's $625 is a figure
# the client named outright and is not a whole number of months, which is why
# nothing may re-derive either from the monthly price.
PERSONAL_MONTHLY = Decimal("59.00")
PERSONAL_YEARLY = Decimal("625.00")
ALL_ACCESS_MONTHLY = Decimal("119.00")
ALL_ACCESS_YEARLY = Decimal("1309.00")

# Personal covers the first four rungs of the published 9-tier ladder.
PERSONAL_MAX_TIER_LEVEL = 4

PLAN_CATALOG = {
    Membership.Plan.PERSONAL: {
        "id": Membership.Plan.PERSONAL,
        "name": "Personal Plan",
        # As with Team Access below: this describes what `PERSONAL_MAX_TIER_LEVEL`
        # actually opens. The pricing page advertises "access to one pathway",
        # which is a narrower offer than the code grants and needs the same
        # per-member choice to be built before it can be stated here.
        "summary": "Pathways in Tiers 1–4 while you stay subscribed.",
        "monthly_price": PERSONAL_MONTHLY,
        "yearly_price": PERSONAL_YEARLY,
        "max_tier_level": PERSONAL_MAX_TIER_LEVEL,
        "includes_advisor": False,
    },
    Membership.Plan.ALL_ACCESS: {
        "id": Membership.Plan.ALL_ACCESS,
        # The plan the client renamed "Team Access". Only the display name
        # moves: `Membership.Plan.ALL_ACCESS` is the stored value, is on every
        # membership row already sold and is what `marketing` and the admin
        # portal key their sponsor seats off, so renaming the enum would be a
        # data migration for a word on a card. This name is what a buyer
        # reads — on the card, on the Stripe line and on their receipt.
        "name": "Team Access",
        # What the code actually opens, which is still every published
        # pathway. The pricing page now advertises "2 pathways of your
        # choice"; honouring that needs a way for a member to *choose* two,
        # which this app has no model for — so this summary keeps describing
        # the real entitlement rather than making the API state a limit it
        # does not enforce. Change both together when that choice is built.
        "summary": "Every published pathway, for as long as you stay subscribed.",
        "monthly_price": ALL_ACCESS_MONTHLY,
        "yearly_price": ALL_ACCESS_YEARLY,
        "max_tier_level": None,
        "includes_advisor": True,
    },
}


def plan_price(plan, interval):
    entry = PLAN_CATALOG[plan]
    if interval == Membership.Interval.YEARLY:
        return entry["yearly_price"]
    return entry["monthly_price"]


def serialize_catalog():
    plans = []
    for entry in PLAN_CATALOG.values():
        plans.append(
            {
                "id": entry["id"],
                "name": entry["name"],
                "summary": entry["summary"],
                "monthly_price": str(entry["monthly_price"]),
                "yearly_price": str(entry["yearly_price"]),
                "max_tier_level": entry["max_tier_level"],
                "includes_advisor": entry["includes_advisor"],
            }
        )
    return plans
