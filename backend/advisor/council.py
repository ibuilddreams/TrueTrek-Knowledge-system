"""The Cool Nerdz advisory council — the roster itself, owned by the live app.

This is the client's real advisory roster from the 26 November 2026 product
review, and it lives here rather than beside the seed command because two
things that are not the seed need it: `AdvisorInquiryCreateView` resolves the
slug a homepage visitor sent to the account the question is delivered to, and
`courses.management.commands._advisor_defs` seeds the accounts from it. Held in
one place so a slug can never mean one advisor to the homepage and another to
the inbox.

**Nothing here may be invented.** Each entry is a claim about a real person, so
it carries their name, the advisor category the client gave them, and the file
name of a photograph only where the review confirmed one is theirs. There are
no biographies, no credentials and no quotes — the five fictional personas this
roster replaced each had one, which was harmless while they were fictional.

`frontend/src/data/advisoryCouncil.js` is the homepage's copy of the same list;
it is static because a marketing page that waited on an API call to render its
advisory section would render an empty one. `courses/tests/test_advisor_seed.py`
asserts the two agree on names, slugs, categories and photographs.

`category` is None for an advisor whose category the client has not confirmed.
They are still seeded and still appear in the student portal's advisor picker,
which lists people; the homepage rail picks a *topic*, so they are absent there
until somebody confirms what theirs is, rather than being given an invented one.
"""

#: The namespace a seeded advisor account is addressed in while no real
#: address is known for them — a def carrying its own `email` uses that
#: instead. A subdomain of the programme's own domain
#: (`settings.PRODUCTION_FRONTEND_URL`) rather than a stranger's, which is the
#: part that matters: a placeholder must not deliver mail to somebody who
#: merely happens to own the domain we invented. The address, real or
#: placeholder, is the key the seed upserts on.
ADVISOR_EMAIL_DOMAIN = "advisors.coolnerdz.com"

#: Domains this roster used to be addressed in.
#:
#: The seed matches an account by email, so changing the domain above would
#: otherwise orphan every account already created and seed a second set beside
#: it — with the first set still holding the questions people had sent them.
#: `seeddata._seed_advisors` renames rather than re-creates, which is the same
#: choice `teacher_onboarding/migrations/0002` made about its video columns and
#: for the same reason: the rows have history on them.
#:
#: An entry here can only be removed once every environment has been reseeded.
LEGACY_ADVISOR_EMAIL_DOMAINS = ("advisors.coolnerdz.invalid",)


#: One row per advisor, in the directory's order.
#:
#: `slug` matches the frontend council's `slug` and names the photograph;
#: `category` matches its `topic` (None where the client has not confirmed
#: one); `image` is None where no confirmed photograph exists, and that advisor
#: seeds without an avatar so `AdvisorPicker` renders their initials, which is
#: honest where a stand-in face would not be.
ADVISOR_DEFS = [
    {
        # The co-founder, and the one seat here that is not a speciality —
        # which is why he leads the roster.
        "slug": "oumar-hill",
        "first_name": "Oumar",
        "last_name": "Hill",
        "category": "Money",
        # The only def that overrides its headline. Everybody else's is
        # generated from their category alone, which is right for a
        # speciality and wrong for the person who founded the place — the
        # homepage card says "Co-founder" and the portal's advisor card has
        # to agree with it.
        "role": "Co-founder",
        "image": "oumar-hill.jpg",
    },
    {
        "slug": "antoine-wade",
        "first_name": "Antoine",
        "last_name": "Wade",
        "category": "Legal",
        "image": "antoine-wade.jpg",
    },
    {
        "slug": "shavaun-ross",
        "first_name": "Shavaun",
        # Spelled as Zillow spells it. An earlier transcript read "Siobhan";
        # the review settled on this one.
        "last_name": "Ross",
        "category": "Real Estate & Investing",
        "image": "shavaun-ross.jpg",
    },
    {
        "slug": "mj-reynolds",
        "first_name": "MJ",
        "last_name": "Reynolds",
        "category": "Athletic Development",
        "image": "mj-reynolds.jpg",
    },
    {
        "slug": "rodney-pryor",
        "first_name": "Rodney",
        # Spelled as USA Basketball spells it; the meeting chat read "Prior".
        "last_name": "Pryor",
        "category": "Development & Mentorship",
        "image": "rodney-pryor.jpg",
    },
    {
        "slug": "ty-edmonds",
        "first_name": "Ty",
        "last_name": "Edmonds",
        # The portrait supplied is labelled Ty Edmonds; the transcript named
        # "Evans" for accounting. Who holds this seat is still open with the
        # client — the name and the photograph here agree with each other,
        # which is the part that has to be right.
        "category": "Accounting & Financial Strategy",
        "image": "ty-edmonds.jpg",
    },
    {
        # Named "Matthew Uchicha" until the client supplied his own spelling,
        # photograph and working address on 3 Dec 2026. The slug moved with
        # the name, so `legacy_emails` below is what carries the account —
        # and the questions already sent to it — across to the new address.
        "slug": "mathew-lee-quay-reyes",
        "first_name": "H. Mathew Lee",
        "last_name": "Quay-Reyes",
        "category": "Marketing & Social Media",
        "image": "mathew-lee-quay-reyes.jpg",
        # A real address the client gave us, not a placeholder on
        # ADVISOR_EMAIL_DOMAIN. Mail sent here reaches him.
        "email": "Matlee@coolnerdz.com",
        "legacy_emails": ["matthew-uchicha@advisors.coolnerdz.com"],
    },
    {
        "slug": "kelly-leonard",
        "first_name": "Kelly",
        "last_name": "Leonard",
        "category": "Teaching",
        # The Threads photograph supplied has not been confirmed as hers. A
        # face against the wrong name is worse than no face.
        "image": None,
    },
    {
        "slug": "dwayne-moore",
        "first_name": "Dwayne",
        "last_name": "Moore",
        # Category still to be confirmed with the client; this is the review's
        # own proposal and the walkthrough's pairing.
        "category": "Pro Athlete, Parent & Coach",
        "image": "dwayne-moore.jpg",
    },
    {
        "slug": "jeremee-williams",
        "first_name": "Jeremee",
        # Spelled as the meeting chat spells it; the transcript read "Jeremy".
        "last_name": "Williams",
        "category": "Technology & Engineering",
        "image": None,  # Photograph requested from the client.
    },
    {
        "slug": "monique-hopkins",
        "first_name": "Monique",
        "last_name": "Hopkins",
        "category": None,  # Not confirmed; see the module docstring.
        "image": None,
    },
    {
        "slug": "linda-hill",
        "first_name": "Linda",
        "last_name": "Hill",
        "category": None,  # Not confirmed; see the module docstring.
        "image": None,
    },
]

#: What an advisor's `InstructorProfile.headline` reads when their category is
#: known, and when it is not. Both are generated from the def rather than
#: written per advisor, so a headline can never say something the directory
#: does not.
HEADLINE_WITH_CATEGORY = "Cool Nerdz advisor · {category}"
HEADLINE_WITHOUT_CATEGORY = "Cool Nerdz advisor"


def advisor_email(slug):
    """The address one advisor's account is keyed on.

    A def may carry a real `email` the client supplied, which is used as it
    stands; everybody else is keyed on a placeholder under
    `ADVISOR_EMAIL_DOMAIN` until somebody puts a real address on the account.
    """
    definition = definition_for(slug)
    if definition and definition.get("email"):
        return definition["email"]
    return f"{slug}@{ADVISOR_EMAIL_DOMAIN}"


def legacy_advisor_emails(slug):
    """Addresses this advisor's account may already be under, oldest first.

    What `seeddata._seed_advisors` looks through before creating anything, so
    a domain change moves the existing account — its primary key, its
    password, and the questions people have sent it — instead of stranding it.

    A def's own `legacy_emails` come first: a slug or an address that changed
    for one advisor alone (a corrected name, a real address replacing a
    placeholder) cannot be derived from the current slug, so it is written
    down beside them.
    """
    definition = definition_for(slug)
    explicit = list(definition.get("legacy_emails") or []) if definition else []
    return explicit + [f"{slug}@{domain}" for domain in LEGACY_ADVISOR_EMAIL_DOMAINS]


def advisor_name(definition):
    return f"{definition['first_name']} {definition['last_name']}"


def advisor_headline(definition):
    """What the portal's advisor card prints under the name.

    Generated from the def rather than written per advisor, so a headline can
    never state more than the directory does. `role` is the one override, for
    an advisor whose standing is not a speciality (see Oumar Hill above); it
    still carries the category beside it, because that is what tells a student
    what to ask them about.
    """
    category = definition.get("category")
    role = definition.get("role")
    if role and category:
        return f"{role} · {category}"
    if role:
        return role
    if category:
        return HEADLINE_WITH_CATEGORY.format(category=category)
    return HEADLINE_WITHOUT_CATEGORY


def advisor_skills(definition):
    """The chips the portal's advisor card shows.

    One chip, the advisor's category, or none at all. `AdvisorPicker` already
    filters out a skill the headline repeats, so this is deliberately not the
    category again under a different label — it is the only structured fact
    this roster holds, and padding it out would mean inventing specialities.
    """
    category = definition.get("category")
    return [category] if category else []


def advisor_slugs():
    """Every slug on the roster, which is what a public form may name."""
    return [definition["slug"] for definition in ADVISOR_DEFS]


def definition_for(slug):
    """One advisor's row, or None for a slug that is not on the roster."""
    for definition in ADVISOR_DEFS:
        if definition["slug"] == slug:
            return definition
    return None
