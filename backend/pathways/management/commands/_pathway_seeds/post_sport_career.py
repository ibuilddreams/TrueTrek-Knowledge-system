"""The Post-Sport Career & Identity Transition Pathway.

The client's "Cool nerdz — 50-Course Post-Sport Career & Identity Transition
Curriculum" master sheet, transcribed verbatim: five Tiers with their Focus
Area column, and fifty courses with their Course Code, Course Title and Core
Competencies columns.

**This sheet has no Target Audience column**, unlike the financial one, so no
course here carries an `audience` key — the builder simply leaves that line out
of the description and the outcomes. That is the one structural difference
between the two seeds and the reason `audience` is optional.

Two framings in the material are load-bearing and an edit should not undo
them. Tier 1 is written for somebody whose career has just ended, in several
cases **not by choice** — PST-102 is injury-forced endings and PST-103 is
grief — so the register is recognition and routing rather than motivation, and
**PST-105** (anxiety, depression and stigma) is the file most easily made
harmful: it teaches a reader to recognise symptoms and find a professional,
and must never read as a substitute for one, which is the same handover
LS-401, MT and the other end-of-career material in this catalog carry. And
Tier 4 is financial education rather than financial advice, in the pattern
LS-201/202/203 and the FIN pathway already follow: **PST-404** (vetting
advisors, agents and business partners) and **PST-405** (family loans and
predatory deals) are the two courses a careless edit could turn into a
recommendation, and neither names a product, a provider or a rate.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "post_sport_career",
    "name": "The Post-Sport Career & Identity Transition Pathway",
    "slug": "the-post-sport-career-identity-transition-pathway",
    "summary": (
        "What happens after the last game: the exit and the identity under it, "
        "translating the locker room into a career, executive presence and the "
        "rooms it opens, the money reset, then owning something of your own."
    ),
    "description": (
        "Fifty courses for the athlete whose career has ended — on schedule, or by "
        "injury, or without warning. It starts where most of this material refuses "
        "to: the exit itself, grief and the psychology of taking off the jersey, "
        "mental health after competition, a body that no longer trains for a season, "
        "and the daily structure that disappears with the practice schedule. Then it "
        "turns outward — translating locker-room skills into the language a hiring "
        "manager reads, a resume and a profile, the career tracks worth knowing "
        "about, and how a corporate culture differs from a team's; then executive "
        "presence, networking that asks for nothing, storytelling, media, and the "
        "first salary negotiation; then the money, where peak checks become steady "
        "cash flow, advisors and agents are vetted rather than trusted, and the "
        "answer to a family loan is a sentence prepared in advance; and it closes on "
        "a second act of one's own — a business, a board seat, a return to the sport "
        "from the other side, a foundation, and the life being built around all of "
        "it. It is education rather than therapy, legal advice or financial advice: "
        "where the material touches genuine distress, a contract or somebody's money "
        "it hands over to a qualified professional rather than standing in for one."
    ),
    "base_price": 499,
    # Lead first, and student athletes lead by a wide margin: every course here
    # is written to an athlete leaving sport. Parents and coaches are the two
    # audiences standing beside that athlete while it happens, entrepreneurs
    # because Tier 5 is a founder curriculum, and institutions because a
    # transition programme is exactly what a college or academy licenses whole.
    #
    # Cool Nerdz is deliberately absent. That card is the non-athlete student
    # track, and a post-sport bundle is not a pathway it can honestly claim —
    # the rule `pathways/audience_defaults.py` states, that each "Who it's for"
    # section keeps only what it can claim rather than listing every bundle.
    "audience_slugs": [
        "student-athletes",
        "parents",
        "coaches",
        "entrepreneurs",
        "institutions-academies",
    ],
    # The Elite Level's focus line names "pro transition" outright; The
    # Pathfinder's is "career exploration, and self-discovery", which is Tiers
    # 1 and 2 of this sheet in the ladder's own words.
    "ladder_tier_names": ["The Elite Level", "The Pathfinder"],
    # The catalog's career/business category, where the CEO, Branding and
    # Entrepreneur courses already sit. Deliberately not Vocational, which
    # holds the Athlete Life Skills courses: that bundle is the life around a
    # career (budgeting, relationships, retirement) and this one is the career
    # itself, and the two are meant to read as different shelves.
    "category": "Professional",
    # The catalog's own segment, as every other pathway carries. The reader
    # here is an adult, which the copy says in its own words rather than
    # leaning on a grade band to say it — and keeping the segment is what keeps
    # these courses in the same /curriculum grade filter buckets as the rest.
    "grade_segment": "Grades 9–12",
    "price_seed": 51051,
    "card_image": "path-post-sport-career.webp",
    "tiers": [
        {
            "name": "Tier 1: Navigating the Exit & Rebuilding Identity",
            "focus_area": "Retirement, Injury-Forced Exits & Non-Sport Identity",
            "difficulty": "BEGINNER",
        },
        {
            "name": "Tier 2: Translating Locker-Room Skills to Business",
            "focus_area": "Skill Translation, Resumes & Career Mapping",
            "difficulty": "BEGINNER",
        },
        {
            "name": "Tier 3: Executive Presence, Networking & Personal Brand",
            "focus_area": "Communication, Rooms of Influence & Relationship Capital",
            "difficulty": "INTERMEDIATE",
        },
        {
            "name": "Tier 4: Financial Transition & Wealth Protection",
            "focus_area": "Cash Flow, Contract Wind-Down & Asset Defense",
            "difficulty": "ADVANCED",
        },
        {
            "name": "Tier 5: Second-Act Entrepreneurship & Leadership Legacy",
            "focus_area": "Ownership, Venture Building & Giving Back",
            "difficulty": "ADVANCED",
        },
    ],
    "courses": [
        # Tier 1: Navigating the Exit & Rebuilding Identity
        {
            "code": "PST-101",
            "name": "Navigating Retirement: Planned vs. Sudden Exits",
            "tier": 1,
            "core": "Exit readiness assessment, transition timeline planning, emotional decompression",
        },
        {
            "code": "PST-102",
            "name": "Processing Injury-Forced Career Endings",
            "tier": 1,
            "core": "Medical grief processing, acceptance strategies, post-rehab purpose building",
        },
        {
            "code": "PST-103",
            "name": "Grief, Loss & the Psychology of Taking Off the Jersey",
            "tier": 1,
            "core": "Identity mourning, psychological detachment, healthy closure rituals",
        },
        {
            "code": "PST-104",
            "name": "Building a Non-Sport Identity & Personal Purpose",
            "tier": 1,
            "core": "Core values discovery, personal mission crafting, non-athletic self-worth",
        },
        {
            "code": "PST-105",
            "name": "Mental Health After Competition: Anxiety, Depression & Stigma",
            "tier": 1,
            "core": "Symptom recognition, therapy navigation, destigmatizing mental wellness",
        },
        {
            "code": "PST-106",
            "name": "Replacing the Locker Room: Finding New Community",
            "tier": 1,
            "core": "Peer network building, alumni groups, intentional social ecosystems",
        },
        {
            "code": "PST-107",
            "name": "Redefining Daily Structure Without Practice Schedules",
            "tier": 1,
            "core": "Routine architecture, morning/evening anchors, self-directed accountability",
        },
        {
            "code": "PST-108",
            "name": "Health & Body Transition: Shifting from Pro Training to Longevity",
            "tier": 1,
            "core": "Sustainable fitness, post-sport nutrition, joint and metabolic longevity",
        },
        {
            "code": "PST-109",
            "name": "Managing Family, Friends & Public Expectations Post-Career",
            "tier": 1,
            "core": "Boundary setting, household role shifts, handling public identity questions",
        },
        {
            "code": "PST-110",
            "name": "Creating Your 90-Day Post-Sport Stabilization Plan",
            "tier": 1,
            "core": "Short-term milestone mapping, daily habit tracking, support team alignment",
        },
        # Tier 2: Translating Locker-Room Skills to Business
        {
            "code": "PST-201",
            "name": "Translating Locker-Room Skills into Corporate Language",
            "tier": 2,
            "core": "Competency mapping, business terminology, reframing athletic achievements",
        },
        {
            "code": "PST-202",
            "name": "Career Exploration: Matching Your Competitive DNA to Roles",
            "tier": 2,
            "core": "Strengths profiling, industry alignment, role-fit evaluation",
        },
        {
            "code": "PST-203",
            "name": "Writing an Athlete-to-Executive Resume & Bio",
            "tier": 2,
            "core": "Impact-driven bullet points, ATS optimization, executive bio storytelling",
        },
        {
            "code": "PST-204",
            "name": "LinkedIn Optimization & Digital Career Positioning",
            "tier": 2,
            "core": "Headline strategy, profile SEO, professional content engagement",
        },
        {
            "code": "PST-205",
            "name": "High-Value Career Tracks: Sales, Ops, Finance & Tech",
            "tier": 2,
            "core": "Industry landscape literacy, compensation structures, entry pathway mapping",
        },
        {
            "code": "PST-206",
            "name": "Upskilling, Certifications & Degree Completion Strategies",
            "tier": 2,
            "core": "Credential ROI evaluation, targeted learning plans, academic re-entry",
        },
        {
            "code": "PST-207",
            "name": "Time Management & Corporate Workflow Fundamentals",
            "tier": 2,
            "core": "Calendar blocking, async collaboration, productivity tool fluency",
        },
        {
            "code": "PST-208",
            "name": "Understanding Corporate Culture vs. Team Culture",
            "tier": 2,
            "core": "Organizational hierarchy, consensus building, corporate feedback loops",
        },
        {
            "code": "PST-209",
            "name": "Turning Coachability into Fast-Track Career Growth",
            "tier": 2,
            "core": "Active listening, rapid iteration, upward management skills",
        },
        {
            "code": "PST-210",
            "name": "Preparing for Informational & Behavioral Interviews",
            "tier": 2,
            "core": "STAR method storytelling, probing questions, post-interview follow-up",
        },
        # Tier 3: Executive Presence, Networking & Personal Brand
        {
            "code": "PST-301",
            "name": "Executive Presence 101: Posture, Voice & Composure",
            "tier": 3,
            "core": "Non-verbal authority, vocal projection, high-stakes composure",
        },
        {
            "code": "PST-302",
            "name": "Business Communication: Emails, Meetings & Boardrooms",
            "tier": 3,
            "core": "Concise memo writing, meeting leadership, boardroom etiquette",
        },
        {
            "code": "PST-303",
            "name": "Strategic Networking Without Asking for Handouts",
            "tier": 3,
            "core": "Value-first outreach, relationship nurturing, authentic reciprocity",
        },
        {
            "code": "PST-304",
            "name": "Leveraging Alumni, Sponsors & Team Ownership Networks",
            "tier": 3,
            "core": "Warm introduction activation, sponsor-to-partner transitions, alumni outreach",
        },
        {
            "code": "PST-305",
            "name": "Finding Mentors, Sponsors & Accountability Partners",
            "tier": 3,
            "core": "Board of advisors curation, mentor-mentee cadence, sponsorship cultivation",
        },
        {
            "code": "PST-306",
            "name": "Storytelling: Using Your Athletic Journey as an Asset",
            "tier": 3,
            "core": "Narrative framing, adversity-to-leadership arcs, audience connection",
        },
        {
            "code": "PST-307",
            "name": "Public Speaking, Media & Keynote Readiness",
            "tier": 3,
            "core": "Stage presence, media interview control, keynote structuring",
        },
        {
            "code": "PST-308",
            "name": "Managing Your Legacy Brand & Social Media Reputation",
            "tier": 3,
            "core": "Digital footprint auditing, brand consistency, crisis communication",
        },
        {
            "code": "PST-309",
            "name": "Reading the Room & Navigating Office Politics",
            "tier": 3,
            "core": "Stakeholder mapping, emotional intelligence, conflict de-escalation",
        },
        {
            "code": "PST-310",
            "name": "Salary Negotiation, Benefits & First-Offer Evaluation",
            "tier": 3,
            "core": "Total compensation analysis, equity/benefits literacy, confident counteroffers",
        },
        # Tier 4: Financial Transition & Wealth Protection
        {
            "code": "PST-401",
            "name": "The Post-Sport Financial Reset: Right-Sizing Burn Rate",
            "tier": 4,
            "core": "Lifestyle auditing, fixed vs. variable expense cutting, burn-rate modeling",
        },
        {
            "code": "PST-402",
            "name": "Transitioning from Peak Checks to Steady Cash Flow",
            "tier": 4,
            "core": "Income smoothing, multi-year budgeting, cash-flow forecasting",
        },
        {
            "code": "PST-403",
            "name": "Managing Pensions, Severance, NIL & Lump-Sum Payouts",
            "tier": 4,
            "core": "Payout distribution strategy, annuity vs. lump-sum math, benefit election",
        },
        {
            "code": "PST-404",
            "name": "Vetting Financial Advisors, Agents & Business Partners",
            "tier": 4,
            "core": "Fiduciary verification, fee structure analysis, background due diligence",
        },
        {
            "code": "PST-405",
            "name": "Saying No to Family Loans & Predatory Deals",
            "tier": 4,
            "core": "Financial boundary scripts, deal red-flag detection, capital preservation",
        },
        {
            "code": "PST-406",
            "name": "Tax Strategy, Healthcare Coverage & Insurance Gaps",
            "tier": 4,
            "core": "Post-contract tax planning, COBRA/private health transition, disability/life coverage",
        },
        {
            "code": "PST-407",
            "name": "Debt Management, Credit Health & Liquidity Reserves",
            "tier": 4,
            "core": "Debt payoff prioritization, credit optimization, 12-month emergency reserves",
        },
        {
            "code": "PST-408",
            "name": "Real Estate Fundamentals: Primary Homes & Cash-Flow Assets",
            "tier": 4,
            "core": "Mortgage right-sizing, cap rate analysis, rental property due diligence",
        },
        {
            "code": "PST-409",
            "name": "Estate Planning, Trusts & Protecting Your Family",
            "tier": 4,
            "core": "Wills and revocable trusts, beneficiary audits, generational asset protection",
        },
        {
            "code": "PST-410",
            "name": "Designing Your Post-Sport Financial Freedom Plan",
            "tier": 4,
            "core": "Long-term wealth targets, passive income roadmap, annual financial reviews",
        },
        # Tier 5: Second-Act Entrepreneurship & Leadership Legacy
        {
            "code": "PST-501",
            "name": "Entrepreneurship 101: Is Ownership Right for You?",
            "tier": 5,
            "core": "Founder readiness assessment, risk tolerance mapping, capital commitment",
        },
        {
            "code": "PST-502",
            "name": "Leveraging Name Recognition into Real Business Equity",
            "tier": 5,
            "core": "Equity vs. endorsement deals, IP licensing, co-founder term sheets",
        },
        {
            "code": "PST-503",
            "name": "Franchising, Real Estate & Small Business Acquisitions",
            "tier": 5,
            "core": "Franchise disclosure review, SMB valuation, operator hiring",
        },
        {
            "code": "PST-504",
            "name": "Building a Consulting, Training or Speaking Practice",
            "tier": 5,
            "core": "Service packaging, corporate retainer pricing, client acquisition",
        },
        {
            "code": "PST-505",
            "name": "Corporate Board Seats, Advisory Roles & Venture Capital",
            "tier": 5,
            "core": "Board governance literacy, LP/angel investing basics, advisory equity",
        },
        {
            "code": "PST-506",
            "name": "Returning to Sports: Coaching, Scouting & Front Office",
            "tier": 5,
            "core": "Front-office career pathways, coaching philosophy, player development",
        },
        {
            "code": "PST-507",
            "name": "Launching a Youth Foundation or 501(c)(3) Nonprofit",
            "tier": 5,
            "core": "Nonprofit governance, grant fundraising, community impact measurement",
        },
        {
            "code": "PST-508",
            "name": "Hiring, Leading Teams & Operational Execution",
            "tier": 5,
            "core": "Talent recruitment, KPI management, scalable operating systems",
        },
        {
            "code": "PST-509",
            "name": "Long-Term Fulfillment: Marriage, Fatherhood/Motherhood & Joy",
            "tier": 5,
            "core": "Work-life integration, family presence, emotional legacy",
        },
        {
            "code": "PST-510",
            "name": "Designing Your 30-Year Second-Act Legacy Blueprint",
            "tier": 5,
            "core": "Multi-decade visioning, impact metrics, enduring personal legacy",
        },
    ],
}
