"""The one rule for a phone number this product collects.

**One country, on purpose.** Everything around a phone field here is written
for a US programme — the clock (`common/dates.py`), the licensing page, the
single entry the country dropdowns offer — so a number is a US number and the
field says so, rather than accepting anything and leaving somebody to discover
at dialling time that it cannot be rung.

It lives in `common/` because two apps collect one: `student_onboarding` asks
an applicant and their guardian for one, and `products` asks a buyer for one
to ring about a parcel. The checkout's used to be a plain `CharField(40)` that
took letters and as many digits as anybody cared to send, which meant the two
fields on one site disagreeing about what a phone number is — and the one
attached to a parcel was the laxer of the two. The frontend half of the same
rule is `frontend/src/lib/phone.js` and `components/ui/PhoneNumberField`;
change one and the other needs the same edit.

**Blank always passes.** The number is optional everywhere it is asked for:
plenty of the applicants this catalog is written for have no phone of their
own, and a buyer who would rather not leave one still gets their parcel.
"""

from rest_framework import serializers

#: Digits in a complete number: the ten national ones behind the country code.
PHONE_NUMBER_DIGITS = 11

#: The country code those eleven digits have to start with.
US_COUNTRY_CODE = "1"

PHONE_NUMBER_ERROR = (
    "Enter a US phone number — ten digits after the "
    f"+{US_COUNTRY_CODE}, for example +1 404-555-0137."
)


def normalize_phone_number(value):
    """A phone number as typed, beside the bare digits in it.

    Returns `(cleaned, digits)`, where `digits` is a **string** rather than a
    count: both of the rules in `validate_us_phone_number` read it — how many
    there are, and whether they begin with `US_COUNTRY_CODE` — and a count can
    only answer the first.

    `cleaned` is kept exactly as it was written, because `+1 404-555-0137` is
    a number somebody can dial off a queue or a packing slip while
    `14045550137` is a string they have to parse in their head.
    """
    cleaned = (value or "").strip()
    return cleaned, "".join(character for character in cleaned if character.isdigit())


def validate_us_phone_number(value):
    """The cleaned number, refused unless it is a US one that can be dialled.

    **Two checks, and the second is the one a form cannot make for you.** The
    count has to be `PHONE_NUMBER_DIGITS` — ten national digits behind the
    country code — and those digits have to *start* with it, or an
    eleven-digit string is eleven digits rather than a number anybody can
    ring. The browser's `PhoneNumberField` produces exactly that shape and can
    produce no other, but it is not the only way into these endpoints, which
    is the whole reason the rule lives here too.
    """
    cleaned, digits = normalize_phone_number(value)
    if not cleaned:
        return cleaned

    if len(digits) != PHONE_NUMBER_DIGITS or not digits.startswith(US_COUNTRY_CODE):
        raise serializers.ValidationError(PHONE_NUMBER_ERROR)
    return cleaned
