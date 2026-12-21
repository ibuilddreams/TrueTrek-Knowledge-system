"""The AI Fluency & Future-Proof Digital Skills Pathway.

The client's "Cool nerdz 50-Course AI Fluency & Future-Proof Digital Skills
Curriculum" master sheet, transcribed verbatim: five Tiers with their Focus
Area column, and fifty courses with their Course Code, Course Title, Target
Audience and Core Competencies columns.

**This sheet's tiers are audiences rather than a difficulty ramp**, which is
the one way it differs in shape from the other two. Tier 1 is for everybody,
Tier 2 for students, Tier 3 for coaches, Tier 4 for entrepreneurs and Tier 5
for seniors and athletes leaving sport — so `difficulty` is read off what each
band actually asks of a reader (automating a business is harder than learning
to prompt) rather than counting upward through the tiers, and the sheet's own
Target Audience column is what tells a reader which band is theirs.

Three framings in the material are load-bearing. **AI-104** (hallucinations,
deepfakes and misinformation) and **AI-107** (ethics, bias and responsible
use) are what keep the rest of the pathway honest: every other course here
teaches somebody to lean on a tool that is confidently wrong some of the time,
and an edit that drops the verification habit turns a fluency curriculum into
a credulity one. **AI-205** (academic integrity) is the one course a student
could read as permission — it is written as institutional policy first,
disclosure second, and never as a technique for not being caught. And the
whole of Tier 5 addresses people who are the primary target of the fraud it
describes: **AI-502** (voice clones, phishing and emergency scams) is the most
safety-critical file in the pathway, and its subject is verification protocols
agreed in advance, not an ability to tell a cloned voice from a real one.

See `__init__.py` for what every key means and what the validator enforces.
"""

SEED = {
    "key": "ai_fluency",
    "name": "The AI Fluency & Future-Proof Digital Skills Pathway",
    "slug": "the-ai-fluency-future-proof-digital-skills-pathway",
    "summary": (
        "AI as a skill rather than a headline: what it is and how to prompt it, "
        "then study workflows, a coach's film and data lab, business automation, "
        "and the safe-tech confidence that keeps all of it from being used on you."
    ),
    "description": (
        "Fifty courses teaching AI as something you use well rather than something "
        "that happens to you. It opens on the foundations everybody needs — what "
        "generative AI actually is, how to prompt it so the answer is usable, how "
        "to spot a hallucination, a deepfake and a bias, and the privacy and "
        "password habits that should go in before the tools do. Then it splits by "
        "who is reading: a student's study and research workflow, from Socratic "
        "tutoring and source verification to exam prep, written with academic "
        "integrity as the first rule rather than a footnote; a coach's film, data "
        "and operations lab, where tagging, scouting reports, practice plans and "
        "parent communication are the hours being bought back; an entrepreneur's "
        "automation stack, from mapping the repetitive work to CRMs, content, "
        "bookkeeping, client data handling and a tool budget that does not quietly "
        "outgrow the revenue; and a safe-tech tier for seniors and for athletes "
        "building something after sport, covering voice-clone scams, telehealth and "
        "banking, a digital legacy, and turning what you already know into work. It "
        "is practical education, not a product recommendation: no tool, provider, "
        "model or price is named as current, because this is the fastest-moving "
        "subject in the catalog and anything named here would be wrong before a "
        "student finished the course."
    ),
    "base_price": 499,
    # Lead first. Cool Nerdz leads because this is the student-facing half of
    # the sheet by volume — Tier 1's "All" plus Tier 2's study workflows is
    # twenty of the fifty courses — and because that card's own copy already
    # promises critical thinking and practical life skills, which AI-104,
    # AI-105 and AI-107 are. It is also the one card with no second bundle
    # written for it, while Student Athletes already leads three.
    #
    # Every other card below is one the sheet's Target Audience column names,
    # except Parents and Institutions: a parent is covered by the twenty
    # courses marked "All" and is the obvious reader of AI-104, AI-105 and
    # AI-110, and a fifty-course AI curriculum spanning students, coaches and
    # staff is exactly what a school or academy licenses whole.
    #
    # Seniors are a quarter of this sheet and have no audience card of their
    # own; "everyone" is the build-your-own prompt rather than an audience, so
    # that material reaches readers through the cards above.
    "audience_slugs": [
        "cool-nerds",
        "coaches",
        "entrepreneurs",
        "student-athletes",
        "parents",
        "institutions-academies",
    ],
    # The Scholar's Foundation names "tech literacy" in its own focus line, and
    # Critical Thinking is "cognitive biases, mental models, risk assessment" —
    # which is AI-104 and AI-107 in the ladder's own words.
    "ladder_tier_names": ["The Scholar's Foundation", "Critical Thinking"],
    # A category of its own, created on the first run. The catalog's existing
    # nine are books, classrooms, families, sport, a workshop and an
    # accountant's desk; none of them is this subject, and filing fifty AI
    # courses under one of them would put the wrong word on the /curriculum
    # Subjects rail as well as the wrong picture on the cards.
    "category": "AI & Digital Skills",
    "grade_segment": "Grades 9–12",
    "price_seed": 51052,
    "card_image": "path-ai-fluency.webp",
    "tiers": [
        {
            "name": "Tier 1: AI & Digital Foundations",
            "focus_area": "AI Literacy, Prompting & Everyday Confidence",
            "difficulty": "BEGINNER",
        },
        {
            "name": "Tier 2: Study, Research & Student Workflows",
            "focus_area": "Academic Mastery, Critical Thinking & Study Systems",
            "difficulty": "BEGINNER",
        },
        {
            "name": "Tier 3: Coaches' Film, Data & Operations Lab",
            "focus_area": "Film/Data Prep, Scouting & Practice Efficiency",
            "difficulty": "INTERMEDIATE",
        },
        {
            "name": "Tier 4: Business Automation & Entrepreneur Systems",
            "focus_area": "Workflow Automation, Content & Small Business Scale",
            "difficulty": "ADVANCED",
        },
        {
            "name": "Tier 5: Senior Safe-Tech & Non-Sport Identity Mastery",
            "focus_area": "Scam-Free Confidence, Longevity & Future-Proof Identity",
            "difficulty": "INTERMEDIATE",
        },
    ],
    "courses": [
        # Tier 1: AI & Digital Foundations
        {
            "code": "AI-101",
            "name": "AI 101: What AI Is, Isn't & How It Actually Works",
            "tier": 1,
            "audience": "All",
            "core": "Distinguish generative AI from traditional software, understand training data limits, and identify practical daily uses.",
        },
        {
            "code": "AI-102",
            "name": "Prompting Fundamentals: Getting Clear, Useful Results",
            "tier": 1,
            "audience": "All",
            "core": "Structure clear prompts with role, context, constraints, and examples to get accurate, repeatable outputs.",
        },
        {
            "code": "AI-103",
            "name": "Everyday AI Assistants: Writing, Planning & Brainstorming",
            "tier": 1,
            "audience": "All",
            "core": "Use AI assistants to draft messages, organize weekly plans, summarize notes, and brainstorm creative options.",
        },
        {
            "code": "AI-104",
            "name": "Spotting Hallucinations, Deepfakes & AI Misinformation",
            "tier": 1,
            "audience": "All",
            "core": "Verify AI claims with primary sources, recognize synthetic media red flags, and apply fact-checking habits.",
        },
        {
            "code": "AI-105",
            "name": "Digital Privacy, Passwords & Safe Account Habits",
            "tier": 1,
            "audience": "All",
            "core": "Create strong passphrases, manage two-factor authentication, and protect personal data when using AI.",
        },
        {
            "code": "AI-106",
            "name": "Smartphones, Cloud Storage & File Organization Basics",
            "tier": 1,
            "audience": "Seniors / All",
            "core": "Organize folders, back up photos and documents to the cloud, and navigate smartphone settings with confidence.",
        },
        {
            "code": "AI-107",
            "name": "AI Ethics, Bias & Responsible Everyday Use",
            "tier": 1,
            "audience": "All",
            "core": "Identify algorithmic bias, respect copyright and consent, and apply ethical judgment in everyday AI decisions.",
        },
        {
            "code": "AI-108",
            "name": "Voice-to-Text, Translation & Accessibility Tools",
            "tier": 1,
            "audience": "Seniors / Students",
            "core": "Use dictation, real-time translation, screen readers, and captioning tools to simplify daily communication.",
        },
        {
            "code": "AI-109",
            "name": "Email, Calendar & Everyday Productivity Cleanup",
            "tier": 1,
            "audience": "All",
            "core": "Triage inboxes with filters, automate calendar reminders, and streamline recurring personal admin tasks.",
        },
        {
            "code": "AI-110",
            "name": "Building Your Personal Safe-Tech Checklist",
            "tier": 1,
            "audience": "All",
            "core": "Establish a repeatable personal checklist for app permissions, privacy settings, and safe AI adoption.",
        },
        # Tier 2: Study, Research & Student Workflows
        {
            "code": "AI-201",
            "name": "AI as a Study Tutor: Breaking Down Tough Concepts",
            "tier": 2,
            "audience": "Students",
            "core": "Use Socratic prompting to unpack complex topics, request analogies, and test comprehension step by step.",
        },
        {
            "code": "AI-202",
            "name": "Research Workflows: Summarizing Articles & Verifying Sources",
            "tier": 2,
            "audience": "Students",
            "core": "Extract key arguments from academic texts, synthesize themes, and cross-check citations for accuracy.",
        },
        {
            "code": "AI-203",
            "name": "Note-Taking Automation & Smart Flashcard Systems",
            "tier": 2,
            "audience": "Students / Athletes",
            "core": "Convert lecture notes into structured outlines and spaced-repetition flashcards for faster retention.",
        },
        {
            "code": "AI-204",
            "name": "Writing Clearly: Outlining, Editing & Tone Refinement",
            "tier": 2,
            "audience": "Students / All",
            "core": "Build logical essay outlines, tighten clarity, and refine tone while preserving authentic personal voice.",
        },
        {
            "code": "AI-205",
            "name": "Academic Integrity: Using AI Ethically Without Cheating",
            "tier": 2,
            "audience": "Students",
            "core": "Follow institutional AI policies, cite AI assistance transparently, and avoid plagiarism or over-reliance.",
        },
        {
            "code": "AI-206",
            "name": "Math, Science & Problem-Solving Walkthroughs",
            "tier": 2,
            "audience": "Students",
            "core": "Use AI for step-by-step STEM problem breakdowns, error diagnosis, and practice problem generation.",
        },
        {
            "code": "AI-207",
            "name": "Time Blocking & Exam Prep with Digital Assistants",
            "tier": 2,
            "audience": "Students / Athletes",
            "core": "Design realistic study schedules, balance practice and coursework, and build countdown exam prep plans.",
        },
        {
            "code": "AI-208",
            "name": "Building Digital Presentations & Visual Projects",
            "tier": 2,
            "audience": "Students / Entrepreneurs",
            "core": "Turn research into clean slide narratives, visual diagrams, and engaging class or pitch presentations.",
        },
        {
            "code": "AI-209",
            "name": "Career Prep: Resumes, Cover Letters & Mock Interviews",
            "tier": 2,
            "audience": "Students / Athletes",
            "core": "Tailor resumes to job descriptions, draft compelling cover letters, and practice behavioral interview answers.",
        },
        {
            "code": "AI-210",
            "name": "Managing Digital Distraction & Study Focus",
            "tier": 2,
            "audience": "Students",
            "core": "Configure focus modes, reduce notification fatigue, and build sustainable deep-work study habits.",
        },
        # Tier 3: Coaches' Film, Data & Operations Lab
        {
            "code": "AI-301",
            "name": "AI for Coaches: Saving 10 Hours a Week on Admin",
            "tier": 3,
            "audience": "Coaches",
            "core": "Automate routine coaching paperwork, meeting notes, and weekly planning to reclaim on-field coaching time.",
        },
        {
            "code": "AI-302",
            "name": "Film Prep 101: Tagging, Clipping & Highlight Automation",
            "tier": 3,
            "audience": "Coaches / Athletes",
            "core": "Streamline game film tagging, organize teaching clips by situation, and build athlete highlight reels.",
        },
        {
            "code": "AI-303",
            "name": "Turning Raw Game Stats into Clear Scouting Reports",
            "tier": 3,
            "audience": "Coaches",
            "core": "Transform box scores and tracking exports into concise, actionable pre-game scouting briefs.",
        },
        {
            "code": "AI-304",
            "name": "Practice Plan Generators & Drill Sequencing Tools",
            "tier": 3,
            "audience": "Coaches",
            "core": "Generate structured practice scripts, time blocks, and progressive drill sequences tailored to team goals.",
        },
        {
            "code": "AI-305",
            "name": "Opponent Tendency Mapping & Data Visualization",
            "tier": 3,
            "audience": "Coaches",
            "core": "Identify opponent play-calling patterns and visualize situational tendencies for rapid staff alignment.",
        },
        {
            "code": "AI-306",
            "name": "Recruiting Board Management & Automated Outreach",
            "tier": 3,
            "audience": "Coaches",
            "core": "Maintain organized prospect pipelines, track evaluation notes, and personalize recruiting follow-ups.",
        },
        {
            "code": "AI-307",
            "name": "Parent & Team Communication Templates & Updates",
            "tier": 3,
            "audience": "Coaches",
            "core": "Create clear, consistent templates for travel itineraries, weekly newsletters, and parent expectations.",
        },
        {
            "code": "AI-308",
            "name": "Athlete Load Tracking, Wellness Logs & Recovery Dashboards",
            "tier": 3,
            "audience": "Coaches / Athletes",
            "core": "Monitor training volume, sleep, and readiness trends in simple dashboards to support athlete recovery.",
        },
        {
            "code": "AI-309",
            "name": "Building Playbooks & Visual Teaching Aids with AI",
            "tier": 3,
            "audience": "Coaches",
            "core": "Convert installation concepts into clean playbook diagrams, terminology guides, and player study sheets.",
        },
        {
            "code": "AI-310",
            "name": "Evaluating Sports Tech Subscriptions Without Overpaying",
            "tier": 3,
            "audience": "Coaches",
            "core": "Audit team software tools, compare ROI against coaching needs, and eliminate redundant subscriptions.",
        },
        # Tier 4: Business Automation & Entrepreneur Systems
        {
            "code": "AI-401",
            "name": "Business Automation 101: Mapping Repetitive Workflows",
            "tier": 4,
            "audience": "Entrepreneurs",
            "core": "Audit daily operations, map bottlenecks, and prioritize high-ROI tasks for no-code automation.",
        },
        {
            "code": "AI-402",
            "name": "AI Voice Agents, IVR Routing & 24/7 Customer Intake",
            "tier": 4,
            "audience": "Entrepreneurs",
            "core": "Design polite AI call routing, intake scripts, and FAQ handling to capture leads around the clock.",
        },
        {
            "code": "AI-403",
            "name": "Automating Scheduling, Reminders & Follow-Up Sequences",
            "tier": 4,
            "audience": "Entrepreneurs / Coaches",
            "core": "Connect booking links, automated SMS/email reminders, and post-meeting follow-ups to reduce no-shows.",
        },
        {
            "code": "AI-404",
            "name": "Content Engines: Drafting Social Posts, Emails & Newsletters",
            "tier": 4,
            "audience": "Entrepreneurs / Athletes",
            "core": "Repurpose core ideas into multi-channel social posts, newsletters, and brand-consistent campaigns.",
        },
        {
            "code": "AI-405",
            "name": "No-Code Databases, CRMs & Client Pipelines",
            "tier": 4,
            "audience": "Entrepreneurs",
            "core": "Build lightweight CRMs and project trackers to manage leads, deliverables, and client statuses.",
        },
        {
            "code": "AI-406",
            "name": "AI for Operations: SOPs, Onboarding & Meeting Summaries",
            "tier": 4,
            "audience": "Entrepreneurs",
            "core": "Document standard operating procedures, automate client onboarding checklists, and summarize team calls.",
        },
        {
            "code": "AI-407",
            "name": "Bookkeeping Prep, Invoicing & Expense Categorization",
            "tier": 4,
            "audience": "Entrepreneurs",
            "core": "Organize receipts, categorize business expenses, and streamline recurring invoicing workflows.",
        },
        {
            "code": "AI-408",
            "name": "Prototyping Websites, Dashboards & Simple Tools with AI",
            "tier": 4,
            "audience": "Entrepreneurs / Students",
            "core": "Rapidly prototype landing pages, internal calculators, and client-facing dashboards using AI builders.",
        },
        {
            "code": "AI-409",
            "name": "Data Privacy, Legal Guardrails & Protecting Client Info",
            "tier": 4,
            "audience": "Entrepreneurs",
            "core": "Implement client data-handling policies, opt-out settings, and compliance guardrails for business AI.",
        },
        {
            "code": "AI-410",
            "name": "Building a Lean, Profitable AI Tech Stack",
            "tier": 4,
            "audience": "Entrepreneurs",
            "core": "Select interoperable, cost-effective AI tools that scale with revenue without software bloat.",
        },
        # Tier 5: Senior Safe-Tech & Non-Sport Identity Mastery
        {
            "code": "AI-501",
            "name": "Safe, Scam-Free Tech Confidence for Seniors",
            "tier": 5,
            "audience": "Seniors",
            "core": "Navigate everyday devices calmly, recognize safe websites, and build confidence without tech overwhelm.",
        },
        {
            "code": "AI-502",
            "name": "Spotting AI Voice Clones, Phishing & Emergency Scams",
            "tier": 5,
            "audience": "Seniors / All",
            "core": "Detect cloned-voice family scams, phishing texts, and urgent payment traps using verification protocols.",
        },
        {
            "code": "AI-503",
            "name": "Telehealth, Online Banking & Everyday App Safety",
            "tier": 5,
            "audience": "Seniors",
            "core": "Use patient portals, online banking, and prescription or delivery apps securely on trusted networks.",
        },
        {
            "code": "AI-504",
            "name": "Using AI for Hobbies, Family History & Daily Companionship",
            "tier": 5,
            "audience": "Seniors",
            "core": "Explore genealogy, recipes, travel planning, and creative storytelling with approachable AI prompts.",
        },
        {
            "code": "AI-505",
            "name": "Digital Legacy: Organizing Passwords, Photos & Records",
            "tier": 5,
            "audience": "Seniors / All",
            "core": "Create an organized, secure digital legacy binder for family access to key accounts, photos, and records.",
        },
        {
            "code": "AI-506",
            "name": "Building a Non-Sport Identity Through Digital Creation",
            "tier": 5,
            "audience": "Athletes",
            "core": "Translate athletic discipline into writing, media, or community projects beyond competitive sports.",
        },
        {
            "code": "AI-507",
            "name": "Turning Athletic Knowledge into Digital Products & Courses",
            "tier": 5,
            "audience": "Athletes / Coaches",
            "core": "Package training frameworks and lived sport insights into guides, workshops, and digital courses.",
        },
        {
            "code": "AI-508",
            "name": "Future-Proof Career Pivots: AI Skills Employers Actually Want",
            "tier": 5,
            "audience": "Athletes / Students",
            "core": "Articulate transferable leadership skills and demonstrate practical AI fluency to modern employers.",
        },
        {
            "code": "AI-509",
            "name": "Launching a Solo Media, Consulting or Advisory Brand with AI",
            "tier": 5,
            "audience": "Athletes / Entrepreneurs",
            "core": "Position a personal advisory brand, streamline content production, and manage client outreach solo.",
        },
        {
            "code": "AI-510",
            "name": "Designing Your Personal Lifelong Digital Fluency Blueprint",
            "tier": 5,
            "audience": "All",
            "core": "Create a personalized 12-month learning roadmap to stay adaptable as AI and digital tools evolve.",
        },
    ],
}
