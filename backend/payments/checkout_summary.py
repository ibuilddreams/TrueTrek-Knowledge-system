"""What the buyer reads on Stripe's own page, beside the card form.

Stripe's hosted Checkout prints the left-hand summary from the session's
`line_items` and prints **exactly** what we send it: a name, an optional
description under it, an optional thumbnail beside it, and a "Qty N" whenever
a line's quantity is more than one. Sent as nothing but a name and an amount
— which is all `services._line_items_for` used to build — a $499 bundle reads
as one bare line of text next to a card form, and a basket of three tees
reads as three, with no picture, no size and no sign of how many of each.
That is the one screen in this flow we do not design and the last one a buyer
sees before paying, so it is worth furnishing properly.

This module is the single place that decides that wording. `quotes.py` works
out what is **owed** and must not grow opinions about prose; `services.py`
translates a quote into Stripe's shape and must not grow opinions about
pathways. So the quote arrives here already priced, and `decorate` fills in
the two display-only fields on each of its lines.

Four rules hold it together.

**It can never stop a payment.** `decorate` catches and logs everything,
leaving the lines exactly as they were priced. A thumbnail that cannot be
resolved must never be the reason somebody cannot buy a course, so every
failure here degrades to the bare name-and-amount summary this replaced.

**Nothing here is a price.** Every figure a description prints is read off
the quote line that was already computed — `quotes.py` is still the only
thing in this app that works out what anything costs.

**An image is only sent if Stripe can actually fetch it.** Stripe loads these
URLs from its own servers, not from the buyer's browser, so the
`http://127.0.0.1:8000/media/...` a development machine builds resolves to
nothing for them and renders as an empty box on a page we cannot patch.
`_fetchable` drops anything that is not absolute http(s) on a publicly
routable host, which means the summary quietly degrades to text on a laptop
and carries photographs in production — rather than carrying broken ones in
both.

**A pathway is pictured by the first course in it.** A `Pathway` has no image
column at all: its card artwork is a file the *frontend* ships, keyed by slug
in `frontend/src/data/pathwayImages.js`, which this server can neither read
nor serve. Restating that map here would make a third copy of it — one the
JS, one the `card_image` note in `_pathway_seeds`, one here — and the copy
that drifts first is always the one nobody renders. The lead course's
thumbnail needs no map, is already served from our own media directory, is a
photograph from the same set the pathway's card was cut from, and is the only
option that also covers a pathway an admin built by hand (which has no entry
in that map and shows a gradient placeholder on its card).
"""

import ipaddress
import logging
import re
from decimal import Decimal
from urllib.parse import urlparse

from django.db.models import Count

from common.image import build_absolute_image_url
from courses.models import Course
from memberships.catalog import PLAN_CATALOG
from pathways.models import Pathway, PathwayCourse
from pathways.services import PATHWAY_COURSE_ORDERING
from products.models import Product, ProductImage

from .models import Payment

logger = logging.getLogger(__name__)

#: Stripe accepts a far longer description than this, but its summary column
#: is narrow and anything past a couple of lines wraps into a wall of grey
#: that buries the price beside it. Two short lines is the shape.
DESCRIPTION_MAX = 180

#: Stripe's own ceiling on a line item's name.
NAME_MAX = 250

#: Hostnames Stripe's servers could never resolve to this deployment, however
#: the URL was built. See `_fetchable`.
_UNREACHABLE_SUFFIXES = (".local", ".localhost", ".internal", ".test", ".invalid")


# --- Text ------------------------------------------------------------------


def _clean(text):
    """One line of plain text, however many the source ran to.

    Bullet characters are folded onto the product's own `·` on the way
    through. A catalog summary written as "Five tiers • Talent ID • Longevity"
    is joined here to facts we separate with `·`, and a line carrying both
    reads as two authors rather than one — which on the last screen before a
    card form is exactly the wrong impression.
    """
    text = re.sub(r"[•●▪·‣]", "·", str(text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    # `·` with no space around it is a different character's job (a decimal
    # point, a Catalan "l·l"); ours is always a separator between facts.
    return re.sub(r"\s*·\s*", " · ", text).strip(" ·")


def _first_paragraph(text):
    """The opening paragraph only.

    A course's own `description` is several blocks — the focus area, the core
    competencies, then a structured line of provider, credits, grade range and
    band. The first is the sentence that says what the course is about; the
    rest belongs on the course page, not on a checkout.
    """
    for block in str(text or "").split("\n\n"):
        block = _clean(block)
        if block:
            return _strip_label(block)
    return ""


#: A column heading carried over from the client's curriculum sheet, as it
#: appears at the front of a course's opening block: "Focus area: Negotiation".
#: Short, titled, and never a sentence — which is what tells it from prose that
#: happens to contain a colon ("What you'll learn: it depends" is not a label).
_LABEL = re.compile(r"^(?P<label>[A-Za-z][A-Za-z'&/ -]{0,23}):\s+(?=\S)")


def _strip_label(text):
    """Prose without its spreadsheet heading.

    A course's first block is written "Focus area: Academic Readiness, …",
    which is right on a course page under a row of other labelled facts and
    wrong beside a card form, where it is the only line of prose and reads as
    a form field. The heading goes; what it introduced is the sentence.
    """
    match = _LABEL.match(text)
    if not match or len(match.group("label").split()) > 3:
        return text
    rest = text[match.end() :].strip()
    return rest or text


def _truncate(text, limit=DESCRIPTION_MAX):
    text = _clean(text)
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip(" ,;:·—–-") + "…"


def _join(*parts):
    """The product's own separator for a run of facts: `a · b · c`."""
    return " · ".join(part for part in (_clean(part) for part in parts) if part)


def _money(amount, currency="USD"):
    amount = Decimal(amount or 0).quantize(Decimal("0.01"))
    if (currency or "").upper() == "USD":
        return f"${amount:,.2f}"
    return f"{amount:,.2f} {str(currency).upper()}"


def _counted(count, singular, plural=None):
    count = int(count or 0)
    if count <= 0:
        return ""
    return f"{count} {singular if count == 1 else (plural or singular + 's')}"


def _duration(minutes):
    minutes = int(minutes or 0)
    if minutes <= 0:
        return ""
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return f"{hours}h {rest}m"
    if hours:
        return f"{hours}h"
    return f"{rest}m"


# --- Images ----------------------------------------------------------------


def _fetchable(url):
    """The URL if Stripe's servers could plausibly load it, otherwise "".

    Not a security check — these are our own URLs, built from our own media
    fields. It exists because the alternative to sending nothing is sending a
    `localhost` URL that renders as a blank frame on somebody else's page.
    """
    if not url:
        return ""
    parsed = urlparse(str(url))
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return ""
    host = parsed.hostname.lower()
    if host == "localhost" or host.endswith(_UNREACHABLE_SUFFIXES):
        return ""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        # An ordinary domain name. Whether it resolves from outside is not
        # something this process can know, and a DNS lookup per checkout to
        # find out would cost more than a missing thumbnail.
        return str(url)
    if (
        address.is_loopback
        or address.is_private
        or address.is_link_local
        or address.is_reserved
        or address.is_unspecified
    ):
        return ""
    return str(url)


def _image_url(request, image_field):
    return _fetchable(build_absolute_image_url(request, image_field))


# --- One kind of line at a time -------------------------------------------


def _reference_ids(quote, reference_type):
    return {
        line.reference_id
        for line in quote.lines
        if line.reference_type == reference_type and line.reference_id
    }


def _decorate_courses(quote, request):
    ids = _reference_ids(quote, "course")
    if not ids:
        return
    courses = {course.id: course for course in Course.objects.filter(id__in=ids)}
    for line in quote.lines:
        if line.reference_type != "course":
            continue
        course = courses.get(line.reference_id)
        if course is None:
            # Deleted between the quote and here, which the fulfilment side
            # will refuse anyway. A line with no picture is the right
            # outcome for this module either way.
            continue
        line.image_url = _image_url(request, course.thumbnail)
        line.description = _truncate(
            _join(
                course.get_difficulty_display(),
                _duration(course.duration_minutes),
                _first_paragraph(course.description),
            )
        )


def _decorate_pathways(quote, request):
    ids = _reference_ids(quote, "pathway")
    if not ids:
        return
    pathways = {
        pathway.id: pathway
        for pathway in Pathway.objects.filter(id__in=ids).annotate(
            course_total=Count("pathway_courses", distinct=True),
            tier_total=Count("pathway_tiers", distinct=True),
        )
    }
    # The courses of every pathway on this quote, in one query, in the order
    # the pathway's own outline lists them — so the thumbnail is the one at
    # the top of the page the buyer came from, and a student's own bundle
    # reads back in the order they built it. A course with no picture is
    # stepped over rather than leaving the line blank.
    lead_images = {}
    titles = {}
    for attachment in (
        PathwayCourse.objects.filter(pathway_id__in=ids)
        .select_related("course")
        .order_by("pathway_id", *PATHWAY_COURSE_ORDERING)
    ):
        if attachment.course.thumbnail:
            lead_images.setdefault(attachment.pathway_id, attachment.course.thumbnail)
        titles.setdefault(attachment.pathway_id, []).append(attachment.course.title)

    for line in quote.lines:
        if line.reference_type != "pathway":
            continue
        pathway = pathways.get(line.reference_id)
        if pathway is None:
            continue
        line.image_url = _image_url(request, lead_images.get(pathway.id))

        if pathway.is_custom:
            # A student's own bundle, built on /pathways/build. It has no
            # `PathwayTier` rows at all — bands are a thing the client's
            # curriculum sheets describe and a student picking courses off a
            # grid never creates — so the tier count below is always zero and
            # `_counted` drops it, leaving the line reading "5 courses" beside
            # catalog bundles that say "50 courses · 4 tiers". That reads as a
            # pathway with its tiers missing rather than as the different kind
            # of thing it is.
            #
            # So this line says what it *is* instead. "Built by you" is the
            # badge the portal and the builder already put on these, used
            # here so the last screen before the card form agrees with the one
            # they came from. The courses follow, because the question
            # somebody has at a checkout about a bundle they assembled
            # themselves is whether it holds what they picked — and unlike a
            # catalog pathway, there is no `summary` to answer it with: the
            # builder's note is optional, is prompted as "What is this pathway
            # for?" rather than what is in it, and runs to 500 characters,
            # which would swallow this whole line on its own.
            line.description = _truncate(
                _join(
                    "Built by you",
                    _counted(pathway.course_total, "course"),
                    ", ".join(titles.get(pathway.id, [])),
                )
            )
            continue

        line.description = _truncate(
            _join(
                _counted(pathway.course_total, "course"),
                _counted(pathway.tier_total, "tier"),
                # `duration_weeks` is 0 across the seeded catalog and
                # `_counted` drops a zero, so this appears only for a pathway
                # somebody actually filled it in on. `difficulty` is
                # deliberately *not* here for the opposite reason: it is
                # BEGINNER on all eighteen because that is the column's
                # default, and nothing can tell a default from a choice — so
                # printing it would tell a coach buying a fifty-course
                # programme that it is for beginners.
                _counted(pathway.duration_weeks, "week"),
                pathway.summary,
            )
        )


def _decorate_membership(quote, request):
    entry = PLAN_CATALOG.get(quote.payload.get("plan"))
    if entry is None:
        return
    for line in quote.lines:
        if line.reference_type != "membership_plan":
            continue
        line.description = _truncate(
            _join(
                entry["summary"],
                "Includes advisor sessions" if entry["includes_advisor"] else "",
            )
        )


def _decorate_products(quote, request):
    ids = _reference_ids(quote, "product")
    products = {product.id: product for product in Product.objects.filter(id__in=ids)}
    first_images = {}
    for image in ProductImage.objects.filter(product_id__in=ids).order_by(
        "product_id", "order", "id"
    ):
        # The gallery's lowest `order` is the card's photograph — the same
        # one the store grid shows — so a buyer recognises the row from the
        # page they put it in the bag from. The rule `payments/assets.py`
        # follows for the Purchases screen.
        first_images.setdefault(image.product_id, image)

    for line in quote.lines:
        if line.reference_type != "product":
            # The shipping line, which is a charge rather than a thing.
            continue
        image = first_images.get(line.reference_id)
        if image is not None:
            line.image_url = _image_url(request, image.image)
        product = products.get(line.reference_id)
        # Deliberately no "$24.00 each" here. Stripe prints its own
        # "Qty 3, $49.00 each" under the name — verified on the live hosted
        # page — so a description that opened with the unit price put the
        # same figure on the screen twice, two lines apart. The description's
        # whole job is to say what the thing *is*.
        line.description = _truncate(
            _first_paragraph(product.description) if product is not None else ""
        )


_DECORATORS = {
    Payment.Kind.COURSE: _decorate_courses,
    Payment.Kind.PATHWAY: _decorate_pathways,
    Payment.Kind.MEMBERSHIP: _decorate_membership,
    Payment.Kind.PRODUCT_ORDER: _decorate_products,
}


# --- The two things `services.py` calls ------------------------------------


def decorate(quote, request=None):
    """Fill in `description` and `image_url` on every line of a priced quote.

    `request` is what makes a media path absolute, so without one (a
    management command, a test calling a quote builder directly) the lines
    simply carry no pictures. Mutates the quote in place and returns it, and
    swallows anything that goes wrong — see the module docstring.
    """
    handler = _DECORATORS.get(quote.kind)
    if handler is None:
        return quote
    try:
        handler(quote, request)
    except Exception:  # pragma: no cover - a summary must never block a sale
        logger.exception(
            "Could not build the checkout summary for a %s quote; "
            "sending names and amounts only.",
            quote.kind,
        )
    return quote


def combined_line(quote):
    """The description and picture for a quote that is charged as one line.

    Stripe has no concept of credit on a one-off session, so a quote carrying
    account credit is sent as a single line whose amount is what is actually
    charged (`services._line_items_for`). Its name is the quote's own
    description — "2 pathways" — which on its own tells the buyer neither
    which two nor why the figure is lower than the one they were quoted. So
    the line says both.
    """
    billable = [line for line in quote.lines if line.amount > 0]
    if len(billable) == 1:
        included = billable[0].description
    else:
        included = ", ".join(line.label for line in billable)
    description = _truncate(
        _join(
            included,
            f"{_money(quote.credit_applied, quote.currency)} account credit applied",
        )
    )
    image_url = next((line.image_url for line in billable if line.image_url), "")
    return description, image_url
