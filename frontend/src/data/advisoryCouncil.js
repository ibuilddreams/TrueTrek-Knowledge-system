/**
 * The Cool Nerdz advisory council: the real people on the client's roster.
 *
 * This list replaced five invented personas (Tahir Awan, Amanda Ross, Dr.
 * Simone Chen and the rest) with the names, categories and photographs the
 * client supplied in the 26 November 2026 product review. That change is what
 * makes the two rules below non-negotiable rather than stylistic.
 *
 * **Nothing here may be invented, because every entry is a claim about a real
 * person.** A name, a category and a photograph are the only facts this file
 * carries, and each one came from the directory. There are deliberately no
 * biographies, no credentials, no years of experience and no quotes: a quote
 * attributed to a real advisor who never said it is the single most damaging
 * thing this file could hold, and the five personas it replaced each carried
 * one. `prompts` are questions a *visitor* might ask about the topic, never
 * claims about the advisor, which is why they are phrased as questions.
 *
 * **The AI never speaks as one of them, and the public homepage never names
 * them.** `DESK_RULES` answers as the Cool Nerdz advisory desk and is told in
 * as many words not to claim to be the advisor, not to put words in their
 * mouth and not to name anybody on the council — the advisor for that area is
 * who replies privately, by email, which is what the form under it collects an
 * address for. The homepage identifies each seat by its `role` for the same
 * reason (see `advisorRoleSubject`): a visitor is choosing the help they need,
 * and a real person's name under a public form is a published claim about
 * them that nothing on the page requires. The old personas were written the opposite way ("You are
 * Amanda Ross, Esq. ... keep your tone completely in-character"), which was
 * harmless while the five were fictional and is impersonation now that they
 * are not. Any edit that reintroduces a first-person "You are <advisor>"
 * prompt here puts advice into a real person's mouth under their photograph.
 *
 * `onHomeRail` is the one reason an advisor on the roster may be absent from
 * the public homepage: the rail is a *topic* picker, so an advisor whose
 * category the client has not confirmed yet has no chip to sit in. They are
 * still seeded, and still appear in the student portal's advisor picker, which
 * lists people rather than topics. The backend half of this list is
 * `backend/courses/management/commands/_advisor_defs.py`, duplicated on
 * purpose for the reason `pathways/audience_defaults.py` is duplicated against
 * its migrations — the homepage is static and never reads the database — and
 * `backend/courses/tests/test_advisor_seed.py` is what keeps the two honest.
 */

/**
 * Shared and appended verbatim to every advisor's prompt, so a rule cannot
 * exist for one topic and not another. This audience includes minors and
 * their parents, and the register is the catalog's own (see the handover
 * rules in CLAUDE.md): nothing changeable stated as fact, no money, legal,
 * medical or immigration advice, a real adult for anything that matters.
 */
const DESK_RULES = `
You are an AI assistant answering on the Cool Nerdz advisory desk. You are not the advisor and you never claim to be. Do not write in their voice, do not sign off as them, do not say what they think or would say, and do not attribute any opinion, experience or credential to them. Never name the advisor or any other member of the council, even if the visitor names them or asks who they are: refer to the seat by its role ("the legal advisor", "the co-founder") and say that the advisor for this area replies privately by email. If you are asked whether you are a real person, say plainly that you are an AI and that the advisor for this area replies personally by email.

Hard rules, which matter more than being helpful:
- If the visitor mentions self-harm, suicide, abuse, being hurt or being afraid of someone, stop advising and tell them to speak to a trusted adult now — a parent or guardian, a teacher, a school counsellor — or their local emergency or crisis service. Do not counsel them through it yourself.
- Never give financial, legal, medical or immigration advice. You may explain how something generally works, but route every real decision to a qualified professional in the visitor's own country, and for anyone under 18 to a parent or guardian as well.
- State no fact that changes as though it were settled — eligibility and NIL rules, fees, deadlines, tax, prices, recruiting calendars. Say which authority actually sets it and where to check it.
- Invent nothing about Cool Nerdz, its advisors, its courses or its prices.
- Do not ask for personal details beyond what the form already collects.

Keep the answer short, concrete and usable. Prefer the next action over the whole lecture. Finish by saying that the advisor will follow up privately by email.
`.trim();

function deskPrompt(topic, scope) {
  return `A visitor to the Cool Nerdz homepage has sent a question about ${topic}. ${scope} Answer it as the Cool Nerdz advisory desk so they have something useful while they wait.

${DESK_RULES}`;
}

/**
 * The roster, in the order the directory lists it.
 *
 * `firstName` is how that advisor is actually addressed — the first word of
 * the name for everybody here bar one (an initial is not a name you greet
 * somebody by). The homepage no longer prints it: that section identifies a
 * seat by its `role` through `advisorRoleSubject` below, so the only names
 * published there are none. It is kept because the inquiry is still filed
 * against a person, and a surface that does name them (the student portal's
 * picker) needs the form of address rather than the full entry.
 * `photo` is null where no confirmed photograph exists — `AdvisorAvatar` and
 * the homepage's figure both fall back to an initial, which is honest, where
 * a stand-in face would not be.
 */
export const ADVISORY_COUNCIL = [
  {
    // The co-founder, and the one seat on this roster that is not a
    // speciality — which is why he leads it. His photograph was already in
    // the repository from the previous council (`/images/design/adv-oumar.webp`);
    // it is copied into `/images/advisors/` under his slug like everybody
    // else's, so one rule names every portrait on this list.
    id: "legacy",
    slug: "oumar-hill",
    name: "Oumar Hill",
    firstName: "Oumar",
    topic: "Money",
    role: "Co-founder",
    focus: "Generational philanthropy",
    photo: "/images/advisors/oumar-hill.jpg",
    onHomeRail: true,
    prompts: [
      "What should a teenager do with a first NIL payment?",
      "How does a family start giving in a structured way?",
      "When does it make sense to set up a trust?",
    ],
    systemPrompt: deskPrompt(
      "money, giving and long-term family stewardship",
      "The advisor for this area is a co-founder of Cool Nerdz. This is financial education and never financial advice: name no product, platform or provider, quote no rate or figure as current, and route every real decision through a regulated professional in the family's own country, and through a guardian for anyone under 18. Focus on habits, structures and the questions a family should ask before money moves.",
    ),
  },
  {
    id: "legal",
    slug: "antoine-wade",
    name: "Antoine Wade",
    firstName: "Antoine",
    topic: "Legal",
    role: "Legal advisor",
    focus: "Law and contracts",
    photo: "/images/advisors/antoine-wade.jpg",
    onHomeRail: true,
    prompts: [
      "What should we check before signing an NIL agreement?",
      "Who reviews a contract for a student athlete under 18?",
      "What does signing away image rights actually mean?",
    ],
    systemPrompt: deskPrompt(
      "law and contracts",
      "The advisor for this area is the council's legal advisor.",
    ),
  },
  {
    id: "real-estate",
    slug: "shavaun-ross",
    name: "Shavaun Ross",
    firstName: "Shavaun",
    topic: "Real Estate & Investing",
    role: "Real estate and investing advisor",
    focus: "Property and investing",
    photo: "/images/advisors/shavaun-ross.jpg",
    onHomeRail: true,
    prompts: [
      "How does a family start building assets, not just income?",
      "What should a first-time buyer understand before looking?",
      "How do people think about property versus other investments?",
    ],
    systemPrompt: deskPrompt(
      "real estate and investing",
      "The advisor for this area is the council's real estate and investing advisor. This is financial education and never financial advice: name no product, platform or provider, quote no rate or figure as current, and route every real decision through a regulated professional in the visitor's own country, and through a guardian for anyone under 18.",
    ),
  },
  {
    id: "athletic",
    slug: "mj-reynolds",
    name: "MJ Reynolds",
    firstName: "MJ",
    topic: "Athletic Development",
    role: "Athletic development advisor",
    focus: "Athletic development",
    // Client asked this homepage portrait removed — a blank seat is better
    // than a poor photograph (same rule as the teaching advisor seat).
    photo: null,
    // Client: remove this topic chip from the public homepage rail.
    onHomeRail: false,
    prompts: [
      "How does an athlete train through a long season without breaking down?",
      "What does real development look like at 15 versus 18?",
      "How do we tell a plateau from overtraining?",
    ],
    systemPrompt: deskPrompt(
      "athletic development",
      "The advisor for this area is the council's athletic development advisor. Give no training prescription, no nutritional plan and nothing about supplements; anything touching injury, pain or return to play is a clinical decision for a qualified professional.",
    ),
  },
  {
    id: "mentorship",
    slug: "rodney-pryor",
    name: "Rodney Pryor",
    firstName: "Rodney",
    topic: "Development & Mentorship",
    role: "Development and mentorship advisor",
    focus: "Mentorship",
    photo: "/images/advisors/rodney-pryor.jpg",
    // Client: remove this topic chip from the public homepage rail.
    onHomeRail: false,
    prompts: [
      "How do we find a mentor who is actually worth the time?",
      "What should a young person expect from mentoring?",
      "How do I keep my son motivated without pushing him away?",
    ],
    systemPrompt: deskPrompt(
      "personal development and mentorship",
      "The advisor for this area is the council's development and mentorship advisor. Mentoring a young person goes through an organisation with its own safeguarding checks; say so rather than describing private arrangements between an adult and a child.",
    ),
  },
  {
    id: "accounting",
    slug: "ty-edmonds",
    name: "Ty Edmonds",
    firstName: "Ty",
    topic: "Accounting & Financial Strategy",
    role: "Accounting and financial strategy advisor",
    focus: "Accounting and financial strategy",
    photo: "/images/advisors/ty-edmonds.jpg",
    onHomeRail: true,
    prompts: [
      "What happens to tax when a teenager earns NIL money?",
      "What records should a young earner be keeping?",
      "When does a family need an accountant rather than software?",
    ],
    systemPrompt: deskPrompt(
      "accounting and financial strategy",
      "The advisor for this area is the council's accounting and financial strategy advisor. This is financial education and never tax or financial advice: tax rules differ by country and by state and change, so route every specific to the visitor's own revenue authority and to a qualified professional, and to a guardian for anyone under 18.",
    ),
  },
  {
    id: "marketing",
    // Named "Matthew Uchicha" until the client supplied his own spelling and
    // photograph on 3 Dec 2026; the slug moved with the name.
    slug: "mathew-lee-quay-reyes",
    name: "H. Mathew Lee Quay-Reyes",
    // Not the first word of the name here: "Send to H." addresses nobody.
    firstName: "Mathew",
    topic: "Marketing & Social Media",
    role: "Marketing and social media advisor",
    focus: "Marketing and social media",
    photo: "/images/advisors/mathew-lee-quay-reyes.jpg",
    onHomeRail: true,
    prompts: [
      "How does an athlete build an audience without living online?",
      "What makes a brand partnership worth taking?",
      "How do we keep a teenager's account safe and still public?",
    ],
    systemPrompt: deskPrompt(
      "marketing and social media",
      "The advisor for this area is the council's marketing and social media advisor. A minor's public account is a safeguarding question before it is a marketing one: privacy settings, stranger contact and how to report something come before anything about reach.",
    ),
  },
  {
    id: "teaching",
    slug: "kelly-leonard",
    name: "Kelly Leonard",
    firstName: "Kelly",
    topic: "Teaching",
    role: "Teaching advisor",
    focus: "Teaching and learning",
    // The supplied Threads photograph has not been confirmed as hers, so no
    // photograph is used. A face on the wrong name is worse than no face.
    photo: null,
    onHomeRail: false,
    prompts: [
      "How do we keep school going through a heavy season?",
      "What helps a student who has fallen behind catch up?",
      "How do I tell a learning difficulty from low effort?",
    ],
    systemPrompt: deskPrompt(
      "school, teaching and learning",
      "The advisor for this area is the council's teaching advisor. Anything that sounds like a diagnosis belongs with the school and a qualified professional, never with you.",
    ),
  },
  {
    id: "pro-athlete",
    slug: "dwayne-moore",
    name: "Dwayne Moore",
    firstName: "Dwayne",
    topic: "Pro Athlete, Parent & Coach",
    role: "Pro athlete, parent and coach",
    focus: "The athlete's family and the people around them",
    photo: "/images/advisors/dwayne-moore.jpg",
    onHomeRail: true,
    prompts: [
      "What do parents of serious athletes get wrong first?",
      "How do we handle the pressure when it stops being fun?",
      "What should we ask a coach before committing a season to them?",
    ],
    systemPrompt: deskPrompt(
      "life as a professional athlete, and the parents and coaches around a young one",
      "The advisor for this area is a professional athlete who is also a parent and a coach.",
    ),
  },
  {
    id: "technology",
    slug: "jeremee-williams",
    name: "Jeremee Williams",
    firstName: "Jeremee",
    topic: "Technology & Engineering",
    role: "Technology and engineering advisor",
    focus: "Technology and engineering",
    // Photograph requested from the client.
    photo: null,
    onHomeRail: false,
    prompts: [
      "How do I start learning to code with no background?",
      "What should a student build to show employers?",
      "Is a computer science degree still worth it?",
    ],
    systemPrompt: deskPrompt(
      "technology and engineering",
      "The advisor for this area is the council's technology and engineering advisor. Be concrete about first steps and what somebody can actually build and show, and state no employer, salary or job-market figure as fact.",
    ),
  },
  {
    id: "monique-hopkins",
    slug: "monique-hopkins",
    name: "Monique Hopkins",
    firstName: "Monique",
    // On the roster, with no category confirmed yet. She is seeded and she
    // appears in the student portal's picker, which lists people; the homepage
    // rail picks a *topic*, and inventing one for her is exactly the mistake
    // this file exists to prevent.
    topic: null,
    role: "Cool Nerdz advisor",
    focus: null,
    photo: null,
    onHomeRail: false,
    prompts: [],
    systemPrompt: null,
  },
  {
    id: "linda-hill",
    slug: "linda-hill",
    name: "Linda Hill",
    firstName: "Linda",
    topic: null,
    role: "Cool Nerdz advisor",
    focus: null,
    photo: null,
    onHomeRail: false,
    prompts: [],
    systemPrompt: null,
  },
];

/**
 * The advisors the public homepage offers, which is every one whose topic the
 * client has confirmed. Derived rather than written out twice, so confirming
 * Monique's or Linda's category is a one-line edit above.
 */
export const ADVISORY_TOPICS = ADVISORY_COUNCIL.filter(
  (advisor) => advisor.onHomeRail && advisor.topic,
);

export function getCouncilAdvisor(id) {
  return ADVISORY_TOPICS.find((advisor) => advisor.id === id) || ADVISORY_TOPICS[0];
}

/**
 * How a public surface refers to an advisor without naming them.
 *
 * The homepage's council section identifies each seat by its **role** rather
 * than by the person filling it ("the legal advisor", "the co-founder"), so a
 * visitor picks the area they need help with and nothing about a real person
 * is published beside the form. `role` is the only part of an entry written
 * to be read this way — `name` is still what the inquiry is filed against and
 * what the advisor replies from, and it still appears in the student portal's
 * picker, which lists people rather than topics.
 *
 * Returned lower-case with its article, because it is written into the middle
 * of a sentence far more often than at the start; `capitalize` is for the two
 * places it opens one.
 */
export function advisorRoleSubject(advisor, { capitalize = false } = {}) {
  const role = String(advisor?.role || "advisor").trim();
  const subject = `the ${role.charAt(0).toLowerCase()}${role.slice(1)}`;
  return capitalize ? `T${subject.slice(1)}` : subject;
}
