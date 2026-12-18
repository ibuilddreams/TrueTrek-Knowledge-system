"""The client's "50-Course Financial Literacy, Taxes & Wealth Protection"
master curriculum sheet, transcribed verbatim.

One module holding the data, so the command beside it
(`seed_financial_pathway.py`) is only the writing logic. Everything here comes
from the sheet and nothing is invented: the five Developmental Tiers with
their "Focus Area" column, and the fifty courses with their Course Code,
Course Title, Target Audience and Core Competencies columns.

Two things about the shape are worth knowing before editing.

**The band a course sits in is the tier it is listed under**, not a second
label on the course — `TIER_DEFS` is walked in order and `COURSE_DEFS` carries
the band's index, so the band a course page names and the band the pathway
outline files it under are one value and cannot drift. That is the same rule
`seeddata._pathway_tier_plan` derived from `subject`, stated directly because
this sheet groups its courses by tier on the page.

**The sheet's Focus Area column is a subject area, not a sentence** ("Budgeting,
Credit Building & Daily Cash Flow"), and it describes the whole band rather
than any one course in it — which is exactly the Cool Nerds academy block's
shape, so a course's description leads with "Focus area: ..." the way CN-101…
CN-655 do rather than with the one-line focus the athlete sheets gave.
"""

PATHWAY_NAME = "The Financial Literacy, Taxes & Wealth Protection Pathway"

# The slug is derived from the name on first creation and is the handle the
# command matches on afterwards, because `PathwayWriteSerializer` does not
# expose it — so it is the one thing about this pathway an admin cannot change.
PATHWAY_SLUG = "the-financial-literacy-taxes-wealth-protection-pathway"

PATHWAY_DEF = {
    "name": PATHWAY_NAME,
    "summary": (
        "Money across a whole life: budgeting and credit, contracts and entities, "
        "taxes and investing, protection from bad advice and scams, then retirement, "
        "estate and the identity that outlasts the paycheck."
    ),
    "description": (
        "Fifty courses taking one reader from a first bank account to an estate plan. "
        "It starts with the daily mechanics — money beliefs, a budget that survives "
        "contact with a real month, credit, debt, an emergency fund and the consumer "
        "traps built to take all of it; then the paperwork money arrives through, where "
        "contracts, entities, lump sums and irregular income decide what is actually "
        "kept; then taxes, investing and the accounts wealth compounds inside; then the "
        "half most curricula skip, which is defending it from bad advisors, Ponzi "
        "schemes, fraud, identity theft and the hardest request of all, the one from "
        "family; and it closes on drawing an income down, Medicare and long-term care, "
        "wills, trusts and heirs, and separating self-worth from net worth. It is "
        "financial education and not financial advice: no product, provider, rate or "
        "figure is named as current, the rules named are one country's instance of a "
        "question every country answers differently, and every real decision is routed "
        "to the reader's own revenue authority, regulator and a qualified professional."
    ),
    # In line with the catalog's other fifty-course bundle (The Coaching
    # Pathway, also 499). An admin can reprice it; see the command's
    # `--keep-pathway-copy` flag for how to stop a rerun overwriting that.
    "base_price": 499,
}

# Lead first. `Pathway.primary_audience` is read off the front of this list,
# the rule `pathways.audience_defaults.primary_audience_slug` already follows.
#
# Student athletes lead because they are the audience the sheet names most
# often (jock taxes, draft checks, NIL revenue, agent and advisor vetting,
# the non-sport identity courses that close Tier 5) and because they are this
# platform's core audience — the same tiebreak The Emotional Intelligence
# Pathway's lead was chosen on. Every other card below is one the sheet's own
# Target Audience column names, except Coaches and Institutions: a coach is an
# adult earning money and is covered by the twenty courses the sheet marks
# "All", and a fifty-course money curriculum is exactly what an academy
# licenses whole.
#
# "everyone" is deliberately absent. That card is the build-your-own prompt
# (`AudienceDetail`'s `isEveryone` branch) and currently lists no pathways;
# putting one on it would change what that page is for.
PATHWAY_AUDIENCE_SLUGS = [
    "student-athletes",
    "entrepreneurs",
    "cool-nerds",
    "parents",
    "coaches",
    "institutions-academies",
]

# Rungs of the `tiers.Tier` unlock ladder this pathway hangs off — the *other*
# axis, which groups whole pathways rather than the courses inside one. Matched
# by name and only ever added, never moved or removed. A pathway attached to no
# rung is invisible in the tier-driven student UI, which is the one state this
# avoids.
#
# The Pathfinder's own focus line is "practical life skills, financial
# independence"; The Elite Level's ends on "foundational wealth building".
LADDER_TIER_NAMES = ["The Pathfinder", "The Elite Level"]

# The catalog's money/wealth/legacy category. Every migrated database already
# has it (`courses/migrations/0006_audience_categories.py`); the command
# get_or_creates it so a fresh one works too.
CATEGORY_NAME = "Legacy & Family Offices"

PROVIDER_NAME = "Cool Nerds"

# Every course in the sheet is written from high school upward, which is the
# grade segment the whole pathway catalog carries and what keeps these courses
# in the same `/curriculum` grade filter buckets as the other nine pathways.
# The sheet's own Target Audience column is what says who each course is for,
# and it travels in the description and the outcomes rather than being implied
# by this.
GRADE_SEGMENT = "Grades 9–12"

# The sheet's five Developmental Tiers, in its own running order, with its
# "Focus Area" column. `difficulty` is the course difficulty every course in
# the band seeds with — the sheet gives no per-course level, and a band is the
# only thing it does grade progression by.
TIER_DEFS = [
    {
        "name": "Tier 1: Core Money Foundations",
        "focus_area": "Budgeting, Credit Building & Daily Cash Flow",
        "difficulty": "BEGINNER",
    },
    {
        "name": "Tier 2: Income, Contracts & Entity Structuring",
        "focus_area": "Contracts, LLCs & Lump-Sum Windfalls",
        "difficulty": "INTERMEDIATE",
    },
    {
        "name": "Tier 3: Taxes, Investing & Asset Building",
        "focus_area": "Tax Strategy, Deductions & Compounding Wealth",
        "difficulty": "INTERMEDIATE",
    },
    {
        "name": "Tier 4: Wealth Protection & Predatory Defense",
        "focus_area": "Avoiding Bad Advisors, Scams & Financial Boundaries",
        "difficulty": "ADVANCED",
    },
    {
        "name": "Tier 5: Retirement Distribution, Estate & Identity Legacy",
        "focus_area": "Estate Basics, Distribution & Non-Sport Identity",
        "difficulty": "ADVANCED",
    },
]

# The fifty courses, grouped by the tier they are listed under and in the
# sheet's running order inside each one. `tier` is the 1-based band index into
# TIER_DEFS above; `audience` and `core` are the sheet's Target Audience and
# Core Competencies columns verbatim.
COURSE_DEFS = [
    # Tier 1: Core Money Foundations
    {
        "code": "FIN-101",
        "name": "Money Mindset, Values & Financial Self-Awareness",
        "tier": 1,
        "audience": "All",
        "core": "Identifying money beliefs, aligning spending with personal values, building financial self-awareness",
    },
    {
        "code": "FIN-102",
        "name": "Budgeting 101: Needs, Wants, Cash Flow & Tracking",
        "tier": 1,
        "audience": "All",
        "core": "Zero-based & 50/30/20 budgeting, categorizing expenses, tracking monthly cash flow",
    },
    {
        "code": "FIN-103",
        "name": "Banking Basics: Checking, High-Yield Savings & Automation",
        "tier": 1,
        "audience": "Students / All",
        "core": "Comparing bank accounts, maximizing APY, automating bill pay and savings transfers",
    },
    {
        "code": "FIN-104",
        "name": "Credit Building 101: Scores, Utilization & History",
        "tier": 1,
        "audience": "Students / Athletes",
        "core": "Understanding FICO factors, maintaining low credit utilization, establishing credit history",
    },
    {
        "code": "FIN-105",
        "name": "Debt Management: Good Debt vs. Bad Debt & Payoff Plans",
        "tier": 1,
        "audience": "All",
        "core": "Evaluating interest rates, debt snowball vs. avalanche methods, avoiding high-APR traps",
    },
    {
        "code": "FIN-106",
        "name": "Emergency Funds & Living Below Your Means",
        "tier": 1,
        "audience": "All",
        "core": "Calculating 3-6 month reserves, liquid savings placement, lifestyle discipline",
    },
    {
        "code": "FIN-107",
        "name": "Reading Pay Stubs, Invoices & Basic Financial Statements",
        "tier": 1,
        "audience": "Students / Entrepreneurs",
        "core": "Interpreting gross vs. net pay, tax withholdings, invoices, and basic balance sheets",
    },
    {
        "code": "FIN-108",
        "name": "Consumer Traps: Financing, Subscriptions & Impulse Spending",
        "tier": 1,
        "audience": "Students / Athletes",
        "core": "Auditing recurring subscriptions, spotting predatory financing terms, impulse control",
    },
    {
        "code": "FIN-109",
        "name": "Insurance Essentials: Auto, Renters, Health & Disability",
        "tier": 1,
        "audience": "All",
        "core": "Evaluating deductibles, coverage limits, and protecting income against unexpected events",
    },
    {
        "code": "FIN-110",
        "name": "Building a Personal Money Dashboard & Annual Reset",
        "tier": 1,
        "audience": "All",
        "core": "Consolidating accounts, tracking key net worth metrics, conducting annual financial reviews",
    },
    # Tier 2: Income, Contracts & Entity Structuring
    {
        "code": "FIN-201",
        "name": "Contracts 101: Reading Fine Print Before You Sign",
        "tier": 2,
        "audience": "Athletes / Entrepreneurs",
        "core": "Identifying key clauses, termination rights, exclusivity terms, and liability risks",
    },
    {
        "code": "FIN-202",
        "name": "Lump-Sum Windfalls: Handling Bonuses, Draft Checks & Inheritances",
        "tier": 2,
        "audience": "Athletes / Seniors",
        "core": "Pausing before spending, tax set-asides, structured allocation of sudden wealth",
    },
    {
        "code": "FIN-203",
        "name": "Cash Flow Management for Irregular & Seasonal Income",
        "tier": 2,
        "audience": "Athletes / Entrepreneurs",
        "core": "Smoothing variable paychecks, building income buffers, budgeting on baseline earnings",
    },
    {
        "code": "FIN-204",
        "name": "LLCs 101: When, Why & How to Form a Business Entity",
        "tier": 2,
        "audience": "Entrepreneurs / Athletes",
        "core": "Assessing liability protection, filing formation documents, maintaining corporate veil",
    },
    {
        "code": "FIN-205",
        "name": "Operating Agreements, EINs & Separating Personal vs. Business Money",
        "tier": 2,
        "audience": "Entrepreneurs",
        "core": "Drafting operating rules, obtaining an EIN, enforcing strict business banking separation",
    },
    {
        "code": "FIN-206",
        "name": "S-Corp vs. LLC vs. Sole Proprietorship Basics",
        "tier": 2,
        "audience": "Entrepreneurs",
        "core": "Comparing tax treatment, self-employment tax savings, and compliance requirements",
    },
    {
        "code": "FIN-207",
        "name": "NIL, Brand Deals & Freelance Revenue Tracking",
        "tier": 2,
        "audience": "Athletes / Students",
        "core": "Tracking 1099 sponsorships, valuing in-kind compensation, managing quarterly tax reserves",
    },
    {
        "code": "FIN-208",
        "name": "Building Business Credit & Accessing Lines of Credit",
        "tier": 2,
        "audience": "Entrepreneurs",
        "core": "Establishing business credit profiles, separating credit lines, responsible leverage",
    },
    {
        "code": "FIN-209",
        "name": "Negotiation Basics: Salary, Rates & Contract Buyouts",
        "tier": 2,
        "audience": "Athletes / Entrepreneurs",
        "core": "Benchmarking market value, structuring performance incentives, evaluating buyout offers",
    },
    {
        "code": "FIN-210",
        "name": "When to Hire a CPA, Attorney or Fiduciary Advisor",
        "tier": 2,
        "audience": "All",
        "core": "Recognizing complex financial triggers, vetting credentials, coordinating advisory teams",
    },
    # Tier 3: Taxes, Investing & Asset Building
    {
        "code": "FIN-301",
        "name": "Taxes 101: Brackets, W-2s, 1099s & Estimated Payments",
        "tier": 3,
        "audience": "All",
        "core": "Understanding marginal vs. effective tax rates, filing forms, and quarterly safe-harbor rules",
    },
    {
        "code": "FIN-302",
        "name": "Tax Deductions, Write-Offs & Clean Record-Keeping",
        "tier": 3,
        "audience": "Entrepreneurs / Athletes",
        "core": "Documenting ordinary and necessary business expenses, audit-proof receipt tracking",
    },
    {
        "code": "FIN-303",
        "name": "Multi-State & Jock Taxes: Where You Earn Matters",
        "tier": 3,
        "audience": "Athletes / Entrepreneurs",
        "core": "Navigating duty-day allocations, non-resident state returns, and tax reciprocity credits",
    },
    {
        "code": "FIN-304",
        "name": "Capital Gains, Dividends & Tax-Advantaged Accounts",
        "tier": 3,
        "audience": "All",
        "core": "Distinguishing short- vs. long-term capital gains, qualified dividends, and tax-loss harvesting",
    },
    {
        "code": "FIN-305",
        "name": "Investing Foundations: Index Funds, Stocks, Bonds & ETFs",
        "tier": 3,
        "audience": "All",
        "core": "Understanding asset classes, expense ratios, compound growth, and passive indexing",
    },
    {
        "code": "FIN-306",
        "name": "Risk Tolerance, Diversification & Avoiding Hype Traps",
        "tier": 3,
        "audience": "All",
        "core": "Aligning asset allocation to time horizons, rebalancing, resisting speculative FOMO",
    },
    {
        "code": "FIN-307",
        "name": "Real Estate as a Wealth Tool: Primary Homes vs. Rentals",
        "tier": 3,
        "audience": "Athletes / Entrepreneurs",
        "core": "Analyzing cap rates, cash-on-cash return, mortgage leverage, and property management",
    },
    {
        "code": "FIN-308",
        "name": "Retirement Accounts: 401(k), IRA, SEP & Solo 401(k)",
        "tier": 3,
        "audience": "All",
        "core": "Maximizing employer matches, contribution limits, Roth vs. Traditional tax treatment",
    },
    {
        "code": "FIN-309",
        "name": "College Funding (529s), Grants & Debt-Free Planning",
        "tier": 3,
        "audience": "Students / Parents",
        "core": "Utilizing 529 tax-free growth, FAFSA strategies, scholarships, and minimizing student loans",
    },
    {
        "code": "FIN-310",
        "name": "Measuring Net Worth vs. Lifestyle Inflation",
        "tier": 3,
        "audience": "All",
        "core": "Calculating assets minus liabilities, tracking savings rate, preventing expense creep",
    },
    # Tier 4: Wealth Protection & Predatory Defense
    {
        "code": "FIN-401",
        "name": "Fiduciary vs. Commission-Based: Vetting Financial Advisors",
        "tier": 4,
        "audience": "Athletes / Seniors",
        "core": "Verifying fiduciary duty, decoding fee structures, checking FINRA/SEC records",
    },
    {
        "code": "FIN-402",
        "name": "Spotting Bad Advisors, Ponzi Schemes & Predatory Contracts",
        "tier": 4,
        "audience": "Athletes / Seniors",
        "core": "Recognizing guaranteed-return red flags, custody verification, and predatory fee traps",
    },
    {
        "code": "FIN-403",
        "name": "Scam Defense: AI Voice Fraud, Phishing & Wire-Transfer Traps",
        "tier": 4,
        "audience": "Seniors / All",
        "core": "Verifying urgent requests, establishing family safe words, preventing wire fraud",
    },
    {
        "code": "FIN-404",
        "name": "Identity Theft Protection, Credit Freezes & Cybersecurity",
        "tier": 4,
        "audience": "All",
        "core": "Placing bureau credit freezes, using 2FA/password managers, monitoring alerts",
    },
    {
        "code": "FIN-405",
        "name": "Saying No to Family Loans, Guilt Requests & Bad Deals",
        "tier": 4,
        "audience": "Athletes / Entrepreneurs",
        "core": "Setting clear gifting budgets, using third-party gatekeepers, protecting relationships",
    },
    {
        "code": "FIN-406",
        "name": "Financial Boundaries in Dating, Marriage & Partnerships",
        "tier": 4,
        "audience": "All",
        "core": "Navigating money talks, prenuptial agreements, joint vs. separate account structures",
    },
    {
        "code": "FIN-407",
        "name": "Asset Protection Basics: Umbrella Policies & Liability Shields",
        "tier": 4,
        "audience": "Entrepreneurs / Athletes",
        "core": "Layering personal umbrella insurance, entity shields, and statutory exemptions",
    },
    {
        "code": "FIN-408",
        "name": "Due Diligence 101: Vetting Investments & Business Pitches",
        "tier": 4,
        "audience": "Athletes / Entrepreneurs",
        "core": "Auditing financials, checking cap tables, avoiding illiquid private-deal traps",
    },
    {
        "code": "FIN-409",
        "name": "Conducting an Annual Fee, Account & Contract Audit",
        "tier": 4,
        "audience": "All",
        "core": "Eliminating hidden advisory/fund fees, consolidating dormant accounts, reviewing contracts",
    },
    {
        "code": "FIN-410",
        "name": "Recovering from Financial Mistakes, Fraud or Bad Investments",
        "tier": 4,
        "audience": "All",
        "core": "Assessing losses, reporting fraud to authorities, executing a structured recovery plan",
    },
    # Tier 5: Retirement Distribution, Estate & Identity Legacy
    {
        "code": "FIN-501",
        "name": "Retirement Distribution 101: Converting Savings to Paychecks",
        "tier": 5,
        "audience": "Seniors / All",
        "core": "Applying safe withdrawal rates, bucket strategies, and tax-efficient drawdown order",
    },
    {
        "code": "FIN-502",
        "name": "Social Security Timing, Pensions & Required Minimum Distributions",
        "tier": 5,
        "audience": "Seniors",
        "core": "Optimizing claiming age, coordinating pension options, calculating RMD schedules",
    },
    {
        "code": "FIN-503",
        "name": "Healthcare Costs, Medicare & Long-Term Care Funding",
        "tier": 5,
        "audience": "Seniors",
        "core": "Navigating Medicare Parts A-D, Medigap, HSAs, and long-term care insurance options",
    },
    {
        "code": "FIN-504",
        "name": "Estate Basics: Wills, Beneficiaries & Power of Attorney",
        "tier": 5,
        "audience": "All",
        "core": "Drafting core directives, updating beneficiary designations, naming healthcare/financial proxies",
    },
    {
        "code": "FIN-505",
        "name": "Trusts 101: Revocable vs. Irrevocable & Protecting Heirs",
        "tier": 5,
        "audience": "Seniors / Athletes",
        "core": "Avoiding probate, structuring spendthrift provisions, shielding generational assets",
    },
    {
        "code": "FIN-506",
        "name": "Charitable Giving, Donor-Advised Funds & Foundations",
        "tier": 5,
        "audience": "Athletes / Entrepreneurs",
        "core": "Maximizing charitable tax deductions, comparing DAFs vs. private foundations",
    },
    {
        "code": "FIN-507",
        "name": "Building a Non-Sport Identity Beyond the Paycheck & Jersey",
        "tier": 5,
        "audience": "Athletes",
        "core": "Transitioning career purpose, developing post-playing skills, decoupling identity from sport",
    },
    {
        "code": "FIN-508",
        "name": "Money & Identity: Separating Self-Worth from Net Worth",
        "tier": 5,
        "audience": "All",
        "core": "Overcoming wealth anxiety, cultivating intrinsic fulfillment, healthy money psychology",
    },
    {
        "code": "FIN-509",
        "name": "Preparing Heirs & Family for Generational Wealth Transfer",
        "tier": 5,
        "audience": "Seniors / Entrepreneurs",
        "core": "Communicating estate plans, educating heirs on stewardship, family governance",
    },
    {
        "code": "FIN-510",
        "name": "Designing Your Lifelong Financial Freedom & Legacy Plan",
        "tier": 5,
        "audience": "All",
        "core": "Synthesizing financial independence goals, impact vision, and long-term action roadmap",
    },
]
