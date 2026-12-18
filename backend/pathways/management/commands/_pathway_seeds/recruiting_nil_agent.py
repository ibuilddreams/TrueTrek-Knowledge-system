"""The Athletic Recruiting, NIL & Agent Literacy Pathway.

The client's "Cool nerdz 50-Course Athletic Recruiting, NIL & Agent Literacy
Curriculum" master sheet, transcribed verbatim: five Tiers with their Focus
Area column, and fifty courses with their Course Code, Course Title, Target
Audience and Core Competencies columns.

**The sheet numbers these courses REC-101…REC-510 and the catalog gives them
NIL-101…NIL-510.** Ten of the sheet's codes — REC-101, 102, 103, 201, 202,
203, 204, 301, 302 and 303 — are already in this catalog, carrying The
Recruiting Readiness Pathway's ten courses and their six or seven
hand-authored modules each. Seeding this sheet against its own codes would
have adopted those rows rather than creating new ones: ten courses would have
been attached to both pathways under the wrong titles, and forty created
beside them. Renaming or replacing them was never an option either, because
each one holds real curriculum a student may have bought and worked through.

So the prefix moves and the sheet's running order is kept, which is exactly
what the Coaching sheet already did (it numbers its courses CN-101…CN-416 and
the catalog keeps COH-101…COH-412, because CN-101…CN-655 is the Cool Nerds
academy block). `NIL-` is the distinguishing half of this sheet's own title
and nothing in the catalog uses it.

**This pathway replaces The Recruiting Readiness Pathway**, at the client's
decision (18 Dec 2026). Its ten courses are not duplicated here — they are
*adopted*: the `adopt` block at the end of this file moves them across and
archives the ten-course bundle once it is empty. They keep their own titles,
their own authored modules and every student's progress; the only thing that
changes is which pathway they hang off.

Where each one lands is read off the sheet's own numbering, which is also how
the old pathway already grouped them, so the two readings agree: REC-1xx into
Tier 1, REC-2xx into Tier 2, REC-3xx into Tier 3. They sit after the sheet's
own courses inside those bands, because `PATHWAY_COURSE_ORDERING` reads the
band first and then the order.

Two framings in the material are load-bearing. Tier 4 is the reason the
pathway exists — **NIL-403** (upfront fees, guarantees and predatory claims)
carries the catalog's standing rule in its sharpest form, that anything
guaranteed is the warning rather than the offer, and **NIL-410** is explicit
that an independent sports attorney reads the contract rather than the person
being paid a commission on it. And every eligibility, portal, disclosure,
amateurism and visa rule in Tiers 1, 3 and 5 differs by association, state,
division and sport and changes between seasons, so these courses teach a
reader to find and verify the rule that governs their own case — PAR-301's
pattern, and the one edit that would make this pathway dangerous is quoting a
bylaw as settled fact.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "recruiting_nil_agent",
    "name": "The Athletic Recruiting, NIL & Agent Literacy Pathway",
    "slug": "the-athletic-recruiting-nil-agent-literacy-pathway",
    "summary": (
        "The recruiting pipeline end to end, then the parts nobody explains: what "
        "an offer is really worth, how the portal actually works, who the person "
        "asking you to sign is, and what the family keeps."
    ),
    "description": (
        "Fifty courses on getting recruited and on not being taken advantage of once "
        "you are. It opens on the foundations — how the pipeline works, what "
        "separates the divisions, the core-course and GPA rules that decide "
        "eligibility before a single coach calls, the recruiting calendar, highlight "
        "film, outreach that gets answered, and which camps are worth the money. "
        "Then it teaches an offer as a document rather than a feeling: verbal versus "
        "written, headcount versus equivalency aid, the cost-of-attendance gap "
        "nobody quotes, depth charts and realistic playing time, injury clauses and "
        "renewal protections, and a family decision matrix for comparing offers "
        "honestly. Then the modern realities — roster limits, revenue sharing, the "
        "portal's windows and its odds, credit transfers, tampering, and declaring "
        "for a draft without losing a year. Then the tier the rest is written for: "
        "who an agent, a marketing rep and an attorney each actually are, how to "
        "check them, the red flags, and the clauses — exclusivity, usage rights, "
        "commission, termination — that decide what a deal is worth. It closes on "
        "disclosure, taxes, separate accounts, family governance, the pressure of "
        "the spotlight, and a four-year blueprint. Every rule it names differs by "
        "association, state, division and sport and changes between seasons, so it "
        "teaches a reader to verify their own: it is education, not legal, tax or "
        "compliance advice, and it routes real decisions to the school's compliance "
        "office and a qualified professional."
    ),
    "base_price": 499,
    # Lead first, and student athletes lead without argument: every course is
    # written to or about one. Parents are the sheet's second-most-named
    # audience and the one doing the aid maths; coaches carry its roster,
    # compliance and locker-room courses; and a recruiting and NIL curriculum
    # is the clearest thing on this platform for a school or academy to
    # license whole.
    #
    # The sheet also names Advisors, who have no audience card — that material
    # reaches them through Coaches and Institutions. Cool Nerdz is absent for
    # the reason it is absent from the post-sport bundle: that card is the
    # non-athlete student track.
    "audience_slugs": [
        "student-athletes",
        "parents",
        "coaches",
        "institutions-academies",
    ],
    # The Recruiting Window's focus line is "securing the offer, official
    # visits, and early NIL preparation" and The Elite Level's opens on "NIL
    # maximization ... complex contract negotiation". Both name this sheet.
    "ladder_tier_names": ["The Recruiting Window", "The Elite Level"],
    # Where the catalog's existing recruiting and mental-toughness courses
    # already sit.
    "category": "Athletic",
    # Genuinely right here rather than a convention followed: this is high
    # school recruiting, and the reader is a prospect or the adult beside them.
    "grade_segment": "Grades 9–12",
    "price_seed": 51053,
    "card_image": "path-recruiting-nil.webp",
    "tiers": [
        {
            "name": "Tier 1: Recruiting Foundations & Eligibility",
            "focus_area": "Timeline, Academics & Protecting Eligibility",
            "difficulty": "BEGINNER",
        },
        {
            "name": "Tier 2: Evaluating Scholarships & Program Fit",
            "focus_area": "Offers, Aid Packages & Roster Math",
            "difficulty": "INTERMEDIATE",
        },
        {
            "name": "Tier 3: NCAA, Transfer Portal & Modern Realities",
            "focus_area": "Portal Mechanics, Revenue Sharing & Retention",
            "difficulty": "INTERMEDIATE",
        },
        {
            "name": "Tier 4: Vetting Agents, Reps & Reading Contracts",
            "focus_area": "Agent Literacy, Red Flags & Fine Print",
            "difficulty": "ADVANCED",
        },
        {
            "name": "Tier 5: Protecting Family Interests & Long-Term Brand",
            "focus_area": "Compliance, Taxes, Ethics & Family Governance",
            "difficulty": "ADVANCED",
        },
    ],
    "courses": [
        # Tier 1: Recruiting Foundations & Eligibility  (sheet: REC-101…REC-110)
        {
            "code": "NIL-101",
            "name": "Recruiting 101: How the College Pipeline Really Works",
            "tier": 1,
            "audience": "All",
            "core": "Mapping the end-to-end recruiting funnel, evaluation stages, and key decision-makers",
        },
        {
            "code": "NIL-102",
            "name": "Division Differences: D1, D2, D3, NAIA & JUCO Realities",
            "tier": 1,
            "audience": "Athletes / Parents",
            "core": "Comparing competition levels, scholarship rules, and academic/athletic balance across divisions",
        },
        {
            "code": "NIL-103",
            "name": "Protecting Eligibility: NCAA Core Courses & GPA Rules",
            "tier": 1,
            "audience": "Athletes / Parents",
            "core": "Tracking 16 core-course requirements, sliding-scale GPA benchmarks, and Eligibility Center registration",
        },
        {
            "code": "NIL-104",
            "name": "Recruiting Timelines, Contact Periods & Dead Periods",
            "tier": 1,
            "audience": "All",
            "core": "Navigating sport-specific recruiting calendars, permissible contact windows, and dead-period rules",
        },
        {
            "code": "NIL-105",
            "name": "Building Highlight Film, Game Clips & Athletic Resumes",
            "tier": 1,
            "audience": "Athletes",
            "core": "Structuring 3-minute coach-ready highlight reels, verified measurables, and concise athletic resumes",
        },
        {
            "code": "NIL-106",
            "name": "Writing Direct Outreach Emails & DMs to College Coaches",
            "tier": 1,
            "audience": "Athletes",
            "core": "Drafting personalized, high-response coach outreach templates with clear academic and film links",
        },
        {
            "code": "NIL-107",
            "name": "Evaluating Camps, Showcases & Combines (Real vs. Cash Grabs)",
            "tier": 1,
            "audience": "Parents / Athletes",
            "core": "Auditing event ROI, verifying college coach attendance, and avoiding pay-to-play traps",
        },
        {
            "code": "NIL-108",
            "name": "Social Media Audits: What Coaches & Brands Actually Check",
            "tier": 1,
            "audience": "Athletes",
            "core": "Cleaning digital footprints, signaling character, and aligning public profiles with NIL readiness",
        },
        {
            "code": "NIL-109",
            "name": "Unofficial vs. Official Visits: Questions to Ask on Campus",
            "tier": 1,
            "audience": "Athletes / Parents",
            "core": "Distinguishing visit rules, budgeting unofficial trips, and asking high-signal campus questions",
        },
        {
            "code": "NIL-110",
            "name": "Keeping Your Recruiting Profile Organized & Up to Date",
            "tier": 1,
            "audience": "All",
            "core": "Maintaining a centralized recruiting tracker, updated transcripts, and regular coach follow-ups",
        },
        # Tier 2: Evaluating Scholarships & Program Fit  (sheet: REC-201…REC-210)
        {
            "code": "NIL-201",
            "name": "Verbal Offers vs. Written Scholarships & Binding Agreements",
            "tier": 2,
            "audience": "Athletes / Parents",
            "core": "Recognizing non-binding verbal offers, NLI/written aid timelines, and commitment verification",
        },
        {
            "code": "NIL-202",
            "name": "Full Ride vs. Partial Aid: Reading Scholarship & Cost Sheets",
            "tier": 2,
            "audience": "Parents / Athletes",
            "core": "Breaking down headcount vs. equivalency aid, tuition-only offers, and net out-of-pocket costs",
        },
        {
            "code": "NIL-203",
            "name": "Hidden Costs of College Sports: Fees, Housing & Stipends",
            "tier": 2,
            "audience": "Parents",
            "core": "Calculating cost-of-attendance gaps, summer school, meal plans, and travel expenses",
        },
        {
            "code": "NIL-204",
            "name": "Roster Math: Depth Charts, Recruiting Classes & Playing Time",
            "tier": 2,
            "audience": "Athletes / Coaches",
            "core": "Analyzing positional depth charts, incoming class sizes, and realistic 4-year playing time paths",
        },
        {
            "code": "NIL-205",
            "name": "Head Coach vs. Position Coach: What Happens If Staff Leaves?",
            "tier": 2,
            "audience": "All",
            "core": "Evaluating program culture stability, coaching turnover clauses, and relationship contingencies",
        },
        {
            "code": "NIL-206",
            "name": "Academic Fit, Majors & Graduation Support Evaluation",
            "tier": 2,
            "audience": "Athletes / Parents",
            "core": "Assessing degree completion rates, lab/clinical conflicts, and academic advising resources",
        },
        {
            "code": "NIL-207",
            "name": "Injury Clauses, Redshirts & Scholarship Renewal Protections",
            "tier": 2,
            "audience": "Parents / Athletes",
            "core": "Reviewing multi-year vs. 1-year aid agreements, medical non-counter protections, and redshirt rules",
        },
        {
            "code": "NIL-208",
            "name": "Walk-On vs. Scholarship Opportunities: Making the Smart Call",
            "tier": 2,
            "audience": "Athletes",
            "core": "Comparing preferred walk-on spots at higher levels against funded offers at lower divisions",
        },
        {
            "code": "NIL-209",
            "name": "Comparing Competing Offers Using a Family Decision Matrix",
            "tier": 2,
            "audience": "Parents / Athletes",
            "core": "Scoring offers objectively across net cost, academic fit, athletic development, and geography",
        },
        {
            "code": "NIL-210",
            "name": "Saying No Gracefully: De-Commitments & Burning No Bridges",
            "tier": 2,
            "audience": "Athletes / Coaches",
            "core": "Communicating declines or de-commitments professionally to preserve long-term coaching relationships",
        },
        # Tier 3: NCAA, Transfer Portal & Modern Realities  (sheet: REC-301…REC-310)
        {
            "code": "NIL-301",
            "name": "Modern NCAA Rules: Roster Limits & Revenue-Sharing Realities",
            "tier": 3,
            "audience": "All",
            "core": "Understanding post-settlement roster caps, revenue-sharing tiers, and institutional aid shifts",
        },
        {
            "code": "NIL-302",
            "name": "Transfer Portal 101: Windows, Entry Rules & Paperwork",
            "tier": 3,
            "audience": "Athletes / Coaches",
            "core": "Executing official portal notification steps, sport-specific windows, and compliance sign-offs",
        },
        {
            "code": "NIL-303",
            "name": "The Reality of the Portal: Odds, Risks & Unclaimed Athletes",
            "tier": 3,
            "audience": "Athletes / Parents",
            "core": "Evaluating realistic portal placement rates, scholarship loss risks, and backup plans",
        },
        {
            "code": "NIL-304",
            "name": "Credit Transfers & Staying on Track to Graduate After Moving",
            "tier": 3,
            "audience": "Athletes",
            "core": "Auditing transferable credits, progress-toward-degree percentages, and eligibility clocks",
        },
        {
            "code": "NIL-305",
            "name": "Tampering, Third-Party Pressure & Protecting Your Eligibility",
            "tier": 3,
            "audience": "All",
            "core": "Identifying impermissible contact, third-party inducements, and reporting compliance risks",
        },
        {
            "code": "NIL-306",
            "name": "Staying Put vs. Entering the Portal: An Honest Evaluation",
            "tier": 3,
            "audience": "Athletes / Parents",
            "core": "Weighing current development trajectory and relationships against uncertain portal opportunities",
        },
        {
            "code": "NIL-307",
            "name": "Post-Graduate, JUCO & International Eligibility Pathways",
            "tier": 3,
            "audience": "Athletes / Coaches",
            "core": "Navigating prep-year clocks, junior college transfer qualifiers, and international amateurism rules",
        },
        {
            "code": "NIL-308",
            "name": "Dual-Sport Athletes & Multi-Sport Compliance Rules",
            "tier": 3,
            "audience": "Athletes / Coaches",
            "core": "Managing counter rules, practice-hour limits, and coach coordination for multi-sport athletes",
        },
        {
            "code": "NIL-309",
            "name": "Managing Locker Room Dynamics & NIL Pay Disparities",
            "tier": 3,
            "audience": "Athletes / Coaches",
            "core": "Sustaining team cohesion, leadership, and focus amid unequal NIL compensation",
        },
        {
            "code": "NIL-310",
            "name": "Understanding Pro-Draft Declarations & Returning to School",
            "tier": 3,
            "audience": "Athletes",
            "core": "Following draft-withdrawal deadlines, agent certification rules, and retaining college eligibility",
        },
        # Tier 4: Vetting Agents, Reps & Reading Contracts  (sheet: REC-401…REC-410)
        {
            "code": "NIL-401",
            "name": "Agent vs. Marketing Rep vs. Attorney: Who Does What?",
            "tier": 4,
            "audience": "All",
            "core": "Distinguishing licensed player agents, NIL marketing reps, and legal counsel scopes",
        },
        {
            "code": "NIL-402",
            "name": "Vetting Agents & Reps: Questions, References & Track Record",
            "tier": 4,
            "audience": "Parents / Athletes",
            "core": "Verifying state/union registrations, client retention history, and verifiable deal volume",
        },
        {
            "code": "NIL-403",
            "name": "Red Flags: Upfront Fees, Guarantees & Predatory Claims",
            "tier": 4,
            "audience": "All",
            "core": "Spotting illegal recruiting inducements, guaranteed-money scams, and inflated fee structures",
        },
        {
            "code": "NIL-404",
            "name": "Reading NIL & Promotional Contracts: Key Clauses Explained",
            "tier": 4,
            "audience": "Athletes / Parents",
            "core": "Decoding scope of work, deliverables, morals clauses, and indemnification language",
        },
        {
            "code": "NIL-405",
            "name": "Exclusivity, Non-Competes & Conflict Clauses",
            "tier": 4,
            "audience": "Athletes / Advisors",
            "core": "Identifying category exclusivity traps, post-term restrictions, and school sponsor conflicts",
        },
        {
            "code": "NIL-406",
            "name": "Usage Rights, Image Licensing & Perpetuity Traps",
            "tier": 4,
            "audience": "Athletes / Parents",
            "core": "Limiting name, image, and likeness usage windows, territories, and paid-media rights",
        },
        {
            "code": "NIL-407",
            "name": "Commission Rates, Payment Schedules & Deliverable Terms",
            "tier": 4,
            "audience": "All",
            "core": "Benchmarking standard NIL/marketing commissions, net-30 payouts, and milestone triggers",
        },
        {
            "code": "NIL-408",
            "name": "Termination Clauses: How to Exit a Bad Representation Deal",
            "tier": 4,
            "audience": "Parents / Athletes",
            "core": "Negotiating mutual exit windows, sunset clauses, and cure periods for non-performance",
        },
        {
            "code": "NIL-409",
            "name": "School Apparel Deals vs. Personal Brand Sponsorships",
            "tier": 4,
            "audience": "Athletes / Coaches",
            "core": "Navigating institutional apparel conflicts, team mark licensing, and game-day restrictions",
        },
        {
            "code": "NIL-410",
            "name": "When to Bring in a Sports Attorney or Independent Reviewer",
            "tier": 4,
            "audience": "All",
            "core": "Setting dollar and complexity thresholds for independent legal and tax review",
        },
        # Tier 5: Protecting Family Interests & Long-Term Brand  (sheet: REC-501…REC-510)
        {
            "code": "NIL-501",
            "name": "NIL Disclosure Rules & School Compliance Reporting",
            "tier": 5,
            "audience": "Athletes / Coaches",
            "core": "Submitting timely NIL deal disclosures via campus portals and meeting state/school rules",
        },
        {
            "code": "NIL-502",
            "name": "Protecting Your Family Name & Saying No to Bad Brands",
            "tier": 5,
            "audience": "Parents / Athletes",
            "core": "Screening prohibited categories, reputational risks, and long-term brand alignment",
        },
        {
            "code": "NIL-503",
            "name": "Taxes on NIL, Stipends & Gear: Setting Aside for the IRS",
            "tier": 5,
            "audience": "Athletes / Parents",
            "core": "Managing 1099 self-employment income, quarterly estimated taxes, and non-cash gear valuations",
        },
        {
            "code": "NIL-504",
            "name": "Opening Separate Accounts & LLC Basics for Athlete Income",
            "tier": 5,
            "audience": "Athletes / Parents",
            "core": "Separating business/personal finances, tracking deductible expenses, and evaluating LLC setup",
        },
        {
            "code": "NIL-505",
            "name": "Family Governance: Keeping Parents, Coaches & Reps Aligned",
            "tier": 5,
            "audience": "Parents / Coaches",
            "core": "Establishing family decision protocols, communication boundaries, and advisory roles",
        },
        {
            "code": "NIL-506",
            "name": "Mental Health & Pressure Management in the Spotlight",
            "tier": 5,
            "audience": "Athletes",
            "core": "Building resilience against social media scrutiny, NIL expectations, and performance anxiety",
        },
        {
            "code": "NIL-507",
            "name": "International Student-Athletes: Visa Limits & NIL Restrictions",
            "tier": 5,
            "audience": "Athletes / Coaches",
            "core": "Complying with F-1 visa employment restrictions, passive income rules, and home-country deals",
        },
        {
            "code": "NIL-508",
            "name": "Protecting Amateurism & High School State Association Rules",
            "tier": 5,
            "audience": "Athletes / Parents",
            "core": "Verifying state high school athletic association NIL rules before signing pre-college deals",
        },
        {
            "code": "NIL-509",
            "name": "Building a Real Post-Sport Network Using Your College Platform",
            "tier": 5,
            "audience": "Athletes",
            "core": "Leveraging alumni networks, internships, and brand partnerships for post-athletic careers",
        },
        {
            "code": "NIL-510",
            "name": "Designing Your 4-Year Eligibility, Brand & Exit Blueprint",
            "tier": 5,
            "audience": "All",
            "core": "Integrating academic milestones, athletic goals, financial reserves, and career transition plans",
        },
    ],
    # The ten courses The Recruiting Readiness Pathway holds, moved into this
    # one. See `__init__.py` for exactly what the command will and will not do
    # with them — in short: it changes which pathway they belong to and
    # nothing else about them, and it never deletes the pathway it takes them
    # from.
    #
    # `tier` is read off the sheet's own numbering (REC-1xx is a Tier 1 code,
    # REC-2xx a Tier 2 code, REC-3xx a Tier 3 code), which is also the
    # grouping the old pathway already gave them — its own three bands are
    # exactly 101/102/103, 201/202/203/204 and 301/302/303 — so a student who
    # knows the old bundle finds them in the same company.
    "adopt": {
        "from_pathway_slug": "the-recruiting-readiness-pathway",
        "archive_source_when_empty": True,
        "courses": [
            {"code": "REC-101", "tier": 1},
            {"code": "REC-102", "tier": 1},
            {"code": "REC-103", "tier": 1},
            {"code": "REC-201", "tier": 2},
            {"code": "REC-202", "tier": 2},
            {"code": "REC-203", "tier": 2},
            {"code": "REC-204", "tier": 2},
            {"code": "REC-301", "tier": 3},
            {"code": "REC-302", "tier": 3},
            {"code": "REC-303", "tier": 3},
        ],
    },
}
