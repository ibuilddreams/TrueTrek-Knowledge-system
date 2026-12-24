"""The Core, Pro and Flagship pathway bundles sold on the pricing page.

Prices are the figures the client named: Core $199, Pro $349, Flagship $549.
The browser sends only the bundle id. This module decides which published
catalog pathways that id opens, and what the bundle costs.

Only pathways named in the pricing meeting are filed under Core or Pro.
A pathway nobody assigned stays off those two bundles until that list is
confirmed. Flagship opens every published catalog pathway, which is what
"Flagship includes everything" means on the pricing page.
"""

from decimal import Decimal

from common.models import Status

from .services import catalog_pathways

BUNDLE_CORE = "core"
BUNDLE_PRO = "pro"
BUNDLE_FLAGSHIP = "flagship"

PRICING_BUNDLES = {
    BUNDLE_CORE: {"name": "Core", "price": Decimal("199.00")},
    BUNDLE_PRO: {"name": "Pro", "price": Decimal("349.00")},
    BUNDLE_FLAGSHIP: {"name": "Flagship", "price": Decimal("549.00")},
}

CORE_SLUGS = frozenset(
    {
        "the-coaching-pathway",
        "the-cool-nerds-pathway",
        "the-entrepreneur-pathway",
    }
)

PRO_SLUGS = frozenset(
    {
        "the-athletic-recruiting-nil-agent-literacy-pathway",
        "the-recruiting-readiness-pathway",
        "the-ai-fluency-future-proof-digital-skills-pathway",
        "the-financial-literacy-taxes-wealth-protection-pathway",
        "the-mental-toughness-pathway",
    }
)


def bundle_entry(bundle_id):
    return PRICING_BUNDLES.get(bundle_id)


def pathways_in_pricing_bundle(bundle_id):
    """Published catalog pathways this bundle opens, in catalog order."""
    published = catalog_pathways().filter(status=Status.PUBLISHED).order_by("id")
    if bundle_id == BUNDLE_FLAGSHIP:
        return list(published)
    if bundle_id == BUNDLE_PRO:
        slugs = CORE_SLUGS | PRO_SLUGS
    elif bundle_id == BUNDLE_CORE:
        slugs = CORE_SLUGS
    else:
        return []
    return list(published.filter(slug__in=slugs))


def allocate_bundle_price(pathways, bundle_price):
    """Split the bundle price across pathways so the shares add up to it.

    Weighted by each pathway's own sticker price. A pathway with no sticker
    still receives an equal share, so a zero-priced row cannot swallow the
    whole bundle.
    """
    price = Decimal(bundle_price).quantize(Decimal("0.01"))
    if not pathways:
        return []
    weights = [Decimal(pathway.base_price or 0) for pathway in pathways]
    weight_total = sum(weights, Decimal("0"))
    if weight_total <= 0:
        weights = [Decimal("1") for _pathway in pathways]
        weight_total = Decimal(len(pathways))

    shares = []
    allocated = Decimal("0.00")
    for index, pathway in enumerate(pathways):
        if index == len(pathways) - 1:
            share = (price - allocated).quantize(Decimal("0.01"))
        else:
            share = (price * weights[index] / weight_total).quantize(Decimal("0.01"))
            allocated += share
        shares.append((pathway, share))
    return shares
