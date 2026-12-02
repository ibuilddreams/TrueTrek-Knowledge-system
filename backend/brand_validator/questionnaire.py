"""The questions the Brand Kit builder asks, in the order it asks them.

They live on the server rather than in the frontend because three things have
to agree about them and must not be allowed to drift: the form the student
fills in, the validation that refuses an incomplete submission, and the prompt
the kit is generated from. The frontend renders whatever
`GET /brand-validator/brand-kit/questions/` returns and knows nothing about any
individual question, so adding one is a single edit here — the same rule that
keeps `teacher_onboarding`'s verification script in one place.

Five steps rather than one long form because a sponsor-ready media kit needs
about twenty answers, and a page of twenty inputs is a page nobody finishes.
Each step is one subject the athlete can answer in one sitting.

Field types the frontend knows how to render: `text`, `textarea`, `email`,
`url` and `social_accounts` (a repeatable row of platform / handle / followers
/ engagement). Anything added here must be one of those or the renderer has
nothing to draw.
"""

#: Platforms offered in the social-accounts rows. "Other" is last and is what
#: makes the list a convenience rather than a restriction — an athlete whose
#: audience is on a platform nobody listed still has somewhere to put it.
SOCIAL_PLATFORMS = [
    "Instagram",
    "TikTok",
    "YouTube",
    "X (Twitter)",
    "Snapchat",
    "Facebook",
    "Twitch",
    "LinkedIn",
    "Other",
]

QUESTION_STEPS = [
    {
        "id": "identity",
        "title": "Who you are",
        "description": "The header of your media kit — the first four seconds a sponsor spends on it.",
        "fields": [
            {
                "key": "full_name",
                "label": "Full name",
                "type": "text",
                "placeholder": "Jordan Ellis",
                "required": True,
                "max_length": 120,
            },
            {
                "key": "sport",
                "label": "Sport",
                "type": "text",
                "placeholder": "Basketball",
                "required": True,
                "max_length": 80,
            },
            {
                "key": "position",
                "label": "Position or event",
                "type": "text",
                "placeholder": "Point guard",
                "required": False,
                "max_length": 80,
            },
            {
                "key": "graduation_year",
                "label": "Graduation year",
                "type": "text",
                "placeholder": "2027",
                "required": False,
                "max_length": 20,
            },
            {
                "key": "school",
                "label": "School, club or team",
                "type": "text",
                "placeholder": "Westside High School",
                "required": False,
                "max_length": 160,
            },
            {
                "key": "location",
                "label": "City and state",
                "type": "text",
                "placeholder": "Atlanta, GA",
                "required": True,
                "max_length": 120,
                # A media kit is sent to strangers. City and state is what a
                # local sponsor needs to know; a street address is not, and
                # the generator is told never to print one.
                "help": "City and state only — never put your home address on a media kit.",
            },
        ],
    },
    {
        "id": "athletics",
        "title": "Your athletic story",
        "description": "What you have actually done. Only what is true — a sponsor can check, and one invented stat ends the conversation.",
        "fields": [
            {
                "key": "achievements",
                "label": "Achievements, stats and awards",
                "type": "textarea",
                "rows": 5,
                "placeholder": "All-Region first team 2025. 18.4 points per game as a junior. Team captain. State semi-finalists 2024.",
                "required": True,
                "max_length": 1500,
                "help": "One per line. Include the real numbers — they are the strongest thing on the page.",
            },
            {
                "key": "season_goals",
                "label": "What you are working towards",
                "type": "textarea",
                "rows": 3,
                "placeholder": "Playing Division I next year, and leading the region in assists this season.",
                "required": False,
                "max_length": 800,
            },
            {
                "key": "academics",
                "label": "Academics and community",
                "type": "textarea",
                "rows": 3,
                "placeholder": "3.8 GPA. Honour roll three years. Volunteer coach at the city youth camp every summer.",
                "required": False,
                "max_length": 800,
                "help": "Local sponsors care about this more than most athletes expect.",
            },
        ],
    },
    {
        "id": "audience",
        "title": "Your audience",
        "description": "A sponsor is buying attention. These are the numbers they look for first.",
        "fields": [
            {
                "key": "social_accounts",
                "label": "Your social platforms",
                "type": "social_accounts",
                "required": False,
                "help": "Add every platform you actually post on. Use your real follower counts — the generator will never make one up for you.",
            },
            {
                "key": "audience_description",
                "label": "Who follows you",
                "type": "textarea",
                "rows": 3,
                "placeholder": "Mostly 13-24, mostly in and around Atlanta. A lot of younger players and their parents.",
                "required": False,
                "max_length": 800,
            },
            {
                "key": "content_style",
                "label": "What you post",
                "type": "textarea",
                "rows": 3,
                "placeholder": "Game highlights, workout clips, and a weekly post about balancing school with training.",
                "required": False,
                "max_length": 800,
            },
        ],
    },
    {
        "id": "offer",
        "title": "What a sponsor gets",
        "description": "The part most media kits leave out, and the reason most of them get no reply.",
        "fields": [
            {
                "key": "deliverables",
                "label": "What you can offer a sponsor",
                "type": "textarea",
                "rows": 5,
                "placeholder": "Two Instagram posts a month. Wearing their logo at every home game. An appearance at one store event per season. A shout-out in every highlight video.",
                "required": True,
                "max_length": 1500,
                "help": "Be specific and be realistic — only promise what you will still be doing in March.",
            },
            {
                "key": "past_partnerships",
                "label": "Past partnerships or features",
                "type": "textarea",
                "rows": 3,
                "placeholder": "Featured in the local paper's season preview. Free gear from a local sports shop in exchange for posts.",
                "required": False,
                "max_length": 800,
            },
            {
                "key": "ideal_sponsors",
                "label": "The kind of business you want to work with",
                "type": "textarea",
                "rows": 3,
                "placeholder": "Local restaurants, gyms, physical therapy clinics, sports shops.",
                "required": False,
                "max_length": 800,
            },
        ],
    },
    {
        "id": "brand",
        "title": "Your brand and contact",
        "description": "How you want to come across, and how a sponsor replies to you.",
        "fields": [
            {
                "key": "brand_words",
                "label": "Three words that describe you",
                "type": "text",
                "placeholder": "Relentless, coachable, local",
                "required": True,
                "max_length": 160,
            },
            {
                "key": "why_you",
                "label": "Why you, and not another athlete",
                "type": "textarea",
                "rows": 4,
                "placeholder": "I grew up two streets from most of these businesses, and the people who follow me are the people who shop in them.",
                "required": False,
                "max_length": 1000,
            },
            {
                "key": "email",
                "label": "Contact email",
                "type": "email",
                "placeholder": "you@example.com",
                "required": True,
                "max_length": 254,
                "help": "Use an address you check. If you are under 18, use one a parent or guardian can see too.",
            },
            {
                "key": "phone",
                "label": "Contact phone (optional)",
                "type": "text",
                "placeholder": "Leave blank if you would rather be emailed",
                "required": False,
                "max_length": 40,
                "help": "Optional on purpose. A media kit goes to people you have never met.",
            },
            {
                "key": "website",
                "label": "Website or highlight reel (optional)",
                "type": "url",
                "placeholder": "https://hudl.com/profile/...",
                "required": False,
                "max_length": 300,
            },
        ],
    },
]

#: The one field whose value is a list of rows rather than a string.
SOCIAL_ACCOUNTS_KEY = "social_accounts"

#: Columns of one social-accounts row, and how long each may be.
SOCIAL_ACCOUNT_FIELDS = {
    "platform": 60,
    "handle": 100,
    "followers": 40,
    "engagement": 80,
}

MAX_SOCIAL_ACCOUNTS = 8


def questionnaire_payload():
    """What the questions endpoint returns.

    The platform list and the row cap ride along rather than being
    hard-coded in the frontend's social-accounts row, for the same reason the
    questions do — a cap the form and the validator disagree about is a
    submission the student cannot fix from the screen that refused it.
    """
    return {
        "steps": QUESTION_STEPS,
        "social_platforms": SOCIAL_PLATFORMS,
        "max_social_accounts": MAX_SOCIAL_ACCOUNTS,
    }
