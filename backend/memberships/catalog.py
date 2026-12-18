from decimal import Decimal

from .models import Membership

# Published membership prices. The pricing page already quoted $59 and $119
# a month; yearly is ten months' price (two months free) until the client
# names the live figures. Editing this file is how the offer changes — there
# is no plan table, the same rule `pricingPlans.js` followed while these
# cards were still "Coming soon".
PERSONAL_MONTHLY = Decimal("59.00")
PERSONAL_YEARLY = Decimal("590.00")
ALL_ACCESS_MONTHLY = Decimal("119.00")
ALL_ACCESS_YEARLY = Decimal("1190.00")

# Personal covers the first four rungs of the published 9-tier ladder.
PERSONAL_MAX_TIER_LEVEL = 4

PLAN_CATALOG = {
    Membership.Plan.PERSONAL: {
        "id": Membership.Plan.PERSONAL,
        "name": "Personal Plan",
        "summary": "Pathways in Tiers 1–4 while you stay subscribed.",
        "monthly_price": PERSONAL_MONTHLY,
        "yearly_price": PERSONAL_YEARLY,
        "max_tier_level": PERSONAL_MAX_TIER_LEVEL,
        "includes_advisor": False,
    },
    Membership.Plan.ALL_ACCESS: {
        "id": Membership.Plan.ALL_ACCESS,
        "name": "All Access",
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
