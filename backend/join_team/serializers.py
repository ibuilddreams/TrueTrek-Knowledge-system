from urllib.parse import urlsplit

from rest_framework import serializers

from .models import TeamEnquiry
from .social import (
    MAX_SOCIAL_LINKS,
    SOCIAL_PLATFORM_VALUES,
    NormalizedUrlField,
)

#: Hosts a LinkedIn profile actually lives on. The country subdomains are
#: real (`uk.linkedin.com/in/…`), which is why this is a suffix check rather
#: than an equality one.
LINKEDIN_HOSTS = ("linkedin.com",)


class SocialLinkSerializer(serializers.Serializer):
    """One `{"platform", "url"}` entry of `TeamEnquiry.social_links`.

    A nested serializer rather than a bare list of strings, because an admin
    reading the enquiry is told *where* each link goes — "Instagram: …" rather
    than a column of URLs they have to open to tell apart.

    LinkedIn is not one of the choices: it has a column of its own, and an
    enquiry carrying two different LinkedIn addresses would have nothing to
    say which is the real one. See `social.py`.
    """

    platform = serializers.ChoiceField(choices=SOCIAL_PLATFORM_VALUES)
    url = NormalizedUrlField()


class TeamEnquirySerializer(serializers.ModelSerializer):
    """What an admin reads back."""

    track_display = serializers.CharField(source="get_track_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = TeamEnquiry
        fields = [
            "id",
            "track",
            "track_display",
            "name",
            "email",
            "focus",
            "location",
            "years_of_experience",
            "linkedin_url",
            "social_links",
            "feedback",
            "status",
            "status_display",
            "created_at",
        ]
        read_only_fields = fields


class TeamEnquiryCreateSerializer(serializers.ModelSerializer):
    """The public form at the bottom of `/join-our-team`.

    `status` is not writable: an enquiry arrives NEW and an admin moves it,
    the rule `partnerships.LicensingBriefingRequestCreateSerializer` and
    `products.ProductOrder` both follow about a row a visitor created.
    """

    # Declared rather than left to `ModelSerializer`, so a pasted
    # `linkedin.com/in/dana` is given its scheme instead of being refused —
    # see `social.NormalizedUrlField`.
    linkedin_url = NormalizedUrlField(required=False, allow_blank=True)
    social_links = SocialLinkSerializer(many=True, required=False)

    class Meta:
        model = TeamEnquiry
        fields = [
            "track",
            "name",
            "email",
            "focus",
            "location",
            "years_of_experience",
            "linkedin_url",
            "social_links",
            "feedback",
        ]
        extra_kwargs = {
            "track": {"required": True},
            "focus": {"required": False, "allow_blank": True},
            "location": {"required": False, "allow_blank": True},
            "years_of_experience": {"required": False, "allow_null": True},
            "feedback": {"required": False, "allow_blank": True},
        }

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Tell us your name.")
        return value

    def validate_focus(self, value):
        return value.strip()

    def validate_location(self, value):
        return value.strip()

    def validate_feedback(self, value):
        return value.strip()

    def validate_linkedin_url(self, value):
        """Refuse a link that is not a LinkedIn one.

        The field is named LinkedIn and the admin's email prints it on a line
        that says so, so an Instagram address pasted here would be announced
        as something it is not. Anywhere else somebody publishes has a home
        one field down, and the error says which.
        """
        if not value:
            return value
        # `urlsplit` rather than a substring test: `https://linkedin.com.evil`
        # contains the string and is not LinkedIn. The value has already been
        # through `NormalizedUrlField`, so it carries a scheme and `hostname`
        # resolves.
        hostname = (urlsplit(value).hostname or "").lower()
        if not any(
            hostname == allowed or hostname.endswith(f".{allowed}")
            for allowed in LINKEDIN_HOSTS
        ):
            raise serializers.ValidationError(
                "That doesn't look like a LinkedIn address. "
                "Add any other profile under “Other profiles” below."
            )
        return value

    def validate_social_links(self, value):
        """Cap the list, drop blanks and refuse the same profile twice.

        The cap is what stops a form post writing an unbounded list into a
        JSON column. The de-duplication is ordinary tidying: somebody who
        pastes the same URL under two platforms meant one of them, and a
        reviewer opening it twice learns nothing the second time.

        Returns plain dicts — DRF hands a nested serializer back as
        `OrderedDict`s, and what goes into a `JSONField` should be the shape
        it will be read back as.
        """
        links = []
        seen = set()
        for entry in value:
            url = (entry.get("url") or "").strip()
            if not url:
                continue
            key = url.lower().rstrip("/")
            if key in seen:
                continue
            seen.add(key)
            links.append({"platform": entry["platform"], "url": url})

        if len(links) > MAX_SOCIAL_LINKS:
            raise serializers.ValidationError(
                f"Please list at most {MAX_SOCIAL_LINKS} profiles."
            )
        return links

    def to_representation(self, instance):
        return TeamEnquirySerializer(instance, context=self.context).data
