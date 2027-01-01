// The school licensing offer, in one place: the estimator and the comparison
// table both read it, so a rate can never be quoted differently in the two
// places a visitor will check it against each other.
//
// These are the figures from the design. They are marketing copy rather than
// anything the backend knows about — there is no licensing model server-side —
// so editing this file is how the offer changes.
export const LICENCE_LEVELS = [
  {
    id: "gold",
    name: "Gold",
    rate: 25,
    compareAtRate: 45,
    tiers: "Tiers 1 to 4",
    scope:
      "Tiers 1 to 4: the core modules for athletic and scholastic readiness.",
  },
  {
    id: "platinum",
    name: "Platinum",
    rate: 50,
    compareAtRate: 75,
    tiers: "Tiers 1 to 8",
    popular: true,
    scope:
      "Tiers 1 to 8, with institutional dashboards, custom colors and compliance alerts.",
  },
  {
    id: "legacy",
    name: "Legacy",
    rate: 75,
    compareAtRate: 100,
    tiers: "Every tier",
    scope:
      "Every tier, plus Trust Office guidance and live advisory webinars.",
  },
];

export const DEFAULT_LEVEL_ID = "platinum";

// `true`/`false` render as a tick or a dash; a string renders as itself.
export const COMPARE_ROWS = [
  { label: "Curriculum tiers", values: ["1 to 4", "1 to 8", "All tiers"] },
  { label: "Student portal, drills and quests", values: [true, true, true] },
  { label: "Counselor progress reports", values: [true, true, true] },
  { label: "Institutional dashboard overlays", values: [false, true, true] },
  { label: "Your colors and insignia", values: [false, true, true] },
  { label: "Compliance and burnout alerts", values: [false, true, true] },
  { label: "Trust Office guidance", values: [false, false, true] },
  { label: "Live advisory webinars", values: [false, false, true] },
];

/**
 * The volume discount, and the reason the estimator has one.
 *
 * **A bigger student body buys a lower per-student rate**, which is how an
 * institutional licence is actually sold and what the figures above are a
 * list price for. Before this, moving the slider multiplied one flat rate and
 * a school of three thousand paid exactly what a school of fifty paid per
 * head — which is not an offer anybody in procurement would recognise, and
 * made the slider the one control on the page that changed nothing worth
 * seeing.
 *
 * The bands are read as "at least this many students", lowest first, and
 * `volumeDiscountFor` walks them from the top — so adding a band is one line
 * here and nothing else needs to know.
 *
 * Like everything else in this file these are marketing copy, not something
 * the backend knows: there is no licensing model server-side, and a quote is
 * a conversation with the partnerships team.
 */
export const VOLUME_DISCOUNTS = [
  { minSeats: 0, percent: 0, label: "List rate" },
  // A school licence now starts at 500 students, and Gold $25, Platinum $50
  // and Legacy $75 are the rates named for that offer. The old 250- and
  // 500-student bands sat at or below that minimum and would quote those
  // rates down. Later bands stay, because they still apply above the minimum.
  { minSeats: 1000, percent: 15, label: "15% volume discount" },
  { minSeats: 2000, percent: 20, label: "20% volume discount" },
];

/** The band a student body falls into. Never undefined — the first band is 0. */
export function volumeDiscountFor(seats) {
  let band = VOLUME_DISCOUNTS[0];
  for (const candidate of VOLUME_DISCOUNTS) {
    if (seats >= candidate.minSeats) band = candidate;
  }
  return band;
}

/**
 * What a school of this size actually pays per student, per year.
 *
 * Rounded to the cent rather than to the dollar, because the figure is
 * multiplied by the student body straight afterwards and rounding first would
 * have the headline fee disagree with the per-student rate printed beside it
 * by a few hundred dollars on a big roster.
 */
export function effectiveRate(rate, seats) {
  const { percent } = volumeDiscountFor(seats);
  return Math.round(rate * (1 - percent / 100) * 100) / 100;
}

/** The annual fee, to the dollar. */
export function annualFee(rate, seats) {
  return Math.round(effectiveRate(rate, seats) * seats);
}

/** What the same roster would have cost at the list rate. */
export function listFee(rate, seats) {
  return rate * seats;
}

export const COUNSELOR_RATIOS = [50, 200, 250, 500];
export const DEFAULT_COUNSELOR_RATIO = 200;

export const SEATS_MIN = 500;
export const SEATS_MAX = 3000;
export const SEATS_STEP = 50;
export const DEFAULT_SEATS = 500;

/**
 * What the briefing form's "Students" field offers.
 *
 * A dropdown rather than a number input, because this question is asked of
 * somebody who often does not know the exact figure and will round anyway —
 * and a free number field on a sales form collects "approx 400?" as often as
 * it collects a number. The bands match the estimator's slider so the two
 * halves of the page talk about the same sizes; `null` is "not sure yet",
 * which is a real answer at the start of a procurement conversation and is
 * sent as no figure at all rather than as a guess.
 */
export const BRIEFING_SEAT_OPTIONS = [
  500, 750, 1000, 1500, 2000, 2500, 3000,
];

export const LICENSING_FAQS = [
  {
    q: "How does school licensing work?",
    a: "We license the full Cool Nerdz framework to high schools, prep schools, athletic conferences and regional academies, with student dashboards and counselor tools.",
  },
  {
    q: "What's the difference between the licensing levels?",
    a: "Gold covers the core modules for athletic and scholastic readiness. Platinum adds institutional dashboards, custom branding and compliance alerts across more tiers. Legacy adds Trust Office guidance and live advisory webinars.",
  },
  {
    q: "Can a partner institution white-label the experience?",
    a: "Yes. Licensed partners can apply school insignia, athletic colors and counselor messaging to the student dashboard, within FERPA and COPPA requirements.",
  },
  {
    q: "Does the price per student come down for a larger school?",
    a: "A school license starts at 500 students. The estimator applies a volume discount as the student body grows, and the figure it shows is what that discount works out to. Your final quote comes from the briefing.",
  },
  {
    q: "How is our students' data protected?",
    a: "Student records are handled within FERPA and COPPA, and a licensed school's roster stays the school's. Student work, recordings and exam footage are served behind a permission check for each viewer rather than a public link, anybody under age joins with a parent or guardian on the account, and we do not sell student data. A school can ask for a student's record to be removed.",
  },
  {
    q: "How do you stop a student simply passing a test?",
    a: "Attempts are limited to three per cycle, and running out without passing only re-opens after the student has been back through the module — the lesson video again and the recap of every lesson with its cheat sheet. No two attempts are the same paper, the final exam is sampled from across the course's own quizzes and opens only once every module is genuinely finished, and an exam can be supervised: the screen recorded for review, copy and paste blocked, screenshot attempts logged, and repeated breaches reported to the teacher and the student's guardians.",
  },
  {
    q: "How do we request a licensing briefing?",
    a: "Use the estimator above, then send the briefing request from the form at the bottom of this page. It goes straight to our partnerships team — you don't need to email anybody.",
  },
];
