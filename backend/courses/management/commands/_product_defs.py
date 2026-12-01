"""The starter merchandise catalog the Store sells.

Like the course photographs, these product shots are **shipped in the
repository** (`_assets/product_images/`) rather than downloaded: a seed run on
a server with no outbound network still ends with a shop that has pictures,
and a merch listing without one is a blank card.

They are the client's own Cool Nerdz products, with the prices their
print-on-demand listings advertise. `seeddata` upserts them by slug and never
deletes, exactly as it treats rewards and quests — a product an admin added
through the portal is not in this list and must survive a reseed, and a
product somebody has already ordered is referenced by an order line
(`ProductOrderItem.product` is PROTECT), so a delete would fail rather than
quietly take the order history with it.

Stock is left untracked throughout (`track_inventory` is off): these are made
to order, so there is no count to keep and nothing ever sells out.
"""

from decimal import Decimal
from pathlib import Path

ASSET_DIR = Path(__file__).resolve().parent / "_assets" / "product_images"

# Where a seeded product photograph lives inside MEDIA_ROOT. Its own folder,
# so `_seed_products` can tell a seeded image from one an admin uploaded
# through the portal (which lands directly in `product_images/`) and never
# replaces the latter.
MEDIA_PREFIX = "product_images/seed"


def source_path(file_name):
    """The shipped file behind `file_name`."""
    return ASSET_DIR / file_name


def media_path(file_name):
    """Where `file_name` lives inside MEDIA_ROOT once stored."""
    return f"{MEDIA_PREFIX}/{file_name}"


# The shop's sections. Upserted by slug before any product, because
# `Product.category` is a required FK — `seeddata` has to create the section
# before it can put anything in it. An admin's own categories are not in this
# list and are never touched; these six are the starter set.
PRODUCT_CATEGORY_DEFS = [
    {"slug": "apparel", "name": "Apparel", "order": 1},
    {"slug": "drinkware", "name": "Drinkware", "order": 2},
    {"slug": "bags-carry", "name": "Bags & carry", "order": 3},
    {"slug": "accessories", "name": "Accessories", "order": 4},
    {"slug": "tech", "name": "Tech", "order": 5},
    {"slug": "other", "name": "Other", "order": 6},
]

# Tee sizes, in the order a buyer expects to read them — not alphabetically,
# which would put L before M and XL before XS.
TEE_SIZES = ["S", "M", "L", "XL", "2XL"]


def _tee_variants(colors, sizes=TEE_SIZES):
    """Every colour crossed with every size, in reading order.

    A tee really is made in each combination, so the cross product is the
    honest list here; it is written out rather than left to the admin because
    a seeded catalog with no sizes would let somebody order a shirt without
    saying which one they wanted.
    """
    return [
        {"color": color, "size": size}
        for color in colors
        for size in sizes
    ]


PRODUCT_DEFS = [
    {
        "slug": "build-your-legacy-tee",
        "name": "Build Your Legacy Tee",
        "category": "apparel",
        "base_price": Decimal("24.00"),
        "is_featured": True,
        "description": (
            "The Build Your Legacy graphic on a soft unisex tee — the full "
            "Cool Nerdz crest with the ball, the books and the flask.\n\n"
            "Printed to order on heavyweight ringspun cotton, so the colour "
            "stays put wash after wash. Fits true to size; size up for a "
            "looser drop."
        ),
        "images": ["legacy-tee-black.jpg", "legacy-tee-grey.jpg"],
        "variants": _tee_variants(["Black", "Sport Grey"]),
    },
    {
        "slug": "build-your-legacy-backpack",
        "name": "Build Your Legacy Backpack",
        "category": "bags-carry",
        "base_price": Decimal("49.00"),
        "is_featured": True,
        "description": (
            "A school-and-practice backpack that carries the crest on the "
            "front and the wordmark under it.\n\n"
            "Padded back panel and straps, a zipped front pocket for the "
            "small things and a mesh side pocket for a bottle. Roomy enough "
            "for a laptop, a binder and a kit."
        ),
        "images": ["legacy-backpack-front.jpg", "legacy-backpack-graffiti.jpg"],
        "variants": [],
    },
    {
        "slug": "learn-play-achieve-laptop-sleeve",
        "name": "Learn · Play · Achieve Laptop Sleeve",
        "category": "tech",
        "base_price": Decimal("20.49"),
        "description": (
            "A padded sleeve in the Learn · Play · Achieve colourway, built "
            "to go in a bag that is already full.\n\n"
            "Soft lining, full-length zip, and the graphic printed edge to "
            "edge across the front."
        ),
        "images": ["laptop-sleeve.jpg"],
        "variants": [],
    },
    {
        "slug": "build-your-legacy-tumbler",
        "name": "Build Your Legacy Tumbler",
        "category": "drinkware",
        "base_price": Decimal("19.24"),
        "description": (
            "A 20oz insulated tumbler with the Build Your Legacy crest "
            "wrapped around it.\n\n"
            "Double-walled stainless steel with a clear press-on lid — keeps "
            "a drink cold through a practice and hot through a first period."
        ),
        "images": ["legacy-tumbler.jpg"],
        # Three colourways, one size — exactly what the listing advertises.
        "variants": [
            {"color": "Stainless"},
            {"color": "Black"},
            {"color": "White"},
        ],
    },
    {
        "slug": "learn-play-achieve-insulated-bottle",
        "name": "Learn · Play · Achieve Insulated Bottle",
        "category": "drinkware",
        "base_price": Decimal("45.78"),
        "description": (
            "A 30oz insulated bottle with a flip straw and a carry handle, "
            "printed with the Learn · Play · Achieve crest.\n\n"
            "Stainless steel, vacuum sealed, and built for a day that runs "
            "from the classroom to the field."
        ),
        "images": ["insulated-bottle.jpg"],
        "variants": [],
    },
    {
        "slug": "coolnerdz-logo-mug",
        "name": "Coolnerdz Logo Mug",
        "category": "drinkware",
        "base_price": Decimal("14.00"),
        "description": (
            "An 11oz ceramic mug carrying the Coolnerdz wordmark and its "
            "flask.\n\n"
            "Dishwasher and microwave safe. Printed on both sides, so it "
            "reads the same whichever hand you pick it up with."
        ),
        "images": [
            "logo-mug-front.jpg",
            "logo-mug-wordmark.jpg",
            "logo-mug-diagonal.jpg",
        ],
        "variants": [],
    },
    {
        "slug": "learn-study-achieve-mug",
        "name": "Learn · Study · Achieve Mug",
        "category": "drinkware",
        "base_price": Decimal("14.00"),
        "description": (
            "The Learn · Study · Achieve crest on an 11oz ceramic mug — the "
            "cap, the book and the flask in full colour.\n\n"
            "Dishwasher and microwave safe."
        ),
        "images": ["learn-study-achieve-mug.jpg"],
        "variants": [],
    },
]
