import { ROUTES, ROUTE_KEYS } from "./routes";
import { PRIMARY_AUDIENCE_SLUG } from "@/data/audiences";
// Read rather than retyped: both labels below had drifted to numbers the rest
// of the site stopped using (11 in the footer, 14 in the nav's tooltip) while
// every other surface said nine.
import { CURRICULUM_TIER_COUNT } from "@/lib/catalog";

// No "Home" entry: the design makes the wordmark the way home, so a separate
// link would be a second control for the same destination. The logo in
// `Navbar` carries that job (and its own title/aria label).
export const NAV_LINKS = [
  // **"Who it's for" leads, ahead of the curriculum.** The order is the order
  // the questions get asked in: somebody arriving does not yet know whether
  // any of this is for them, and a catalog read before that question is
  // answered is a list of courses with nobody in it. The audience pages are
  // also what route a reader to the right pathways, so the curriculum reads
  // better second. This one list draws both the desktop bar and the mobile
  // drawer (`Navbar`, `MobileMenu`), so the two cannot disagree about it.
  {
    id: "nav-link-audiences",
    key: ROUTE_KEYS.AUDIENCES,
    href: `${ROUTES.AUDIENCES}/${PRIMARY_AUDIENCE_SLUG}`,
    label: "Who it's for",
    mobileLabel: "Who It's For",
    title: "See the pathways built for each kind of learner",
  },
  {
    id: "nav-link-curriculum",
    key: ROUTE_KEYS.CURRICULUM,
    href: ROUTES.CURRICULUM,
    label: "Curriculum",
    mobileLabel: "Curriculum Core",
    title: `How we measure success across ${CURRICULUM_TIER_COUNT} tiers`,
  },
  {
    id: "nav-link-pricing",
    key: ROUTE_KEYS.PRICING,
    href: ROUTES.PRICING,
    label: "Pricing",
    mobileLabel: "Pricing & Plans",
    title: "What a course, a pathway and a school license cost",
  },
  {
    id: "nav-link-store",
    key: ROUTE_KEYS.STORE,
    href: ROUTES.STORE,
    label: "Shop",
    mobileLabel: "The Shop",
    title: "Cool Nerdz tees, mugs, tumblers and bags",
  },
  {
    id: "nav-link-partnerships",
    key: ROUTE_KEYS.PARTNERSHIPS,
    href: ROUTES.PARTNERSHIPS,
    label: "For schools",
    mobileLabel: "For Schools",
    title: "License the curriculum and portal for your whole school",
  },
  {
    id: "nav-link-join-team",
    key: ROUTE_KEYS.JOIN_TEAM,
    href: ROUTES.JOIN_TEAM,
    label: "Join our team",
    mobileLabel: "Join Our Team",
    title: "Teach a course or join the advisory council",
  },
  {
    id: "nav-link-faq",
    key: ROUTE_KEYS.FAQ,
    href: ROUTES.FAQ,
    label: "FAQ",
    mobileLabel: "FAQ & Support",
    title: "Review frequently asked questions about Cool Nerdz",
  },
];

export const FOOTER_LINKS = [
  { href: ROUTES.CURRICULUM, label: "How we measure success" },
  { href: ROUTES.PRICING, label: "Pricing & Plans" },
  { href: ROUTES.PARTNERSHIPS, label: "School Licensing cost" },
  // Also in NAV_LINKS, and in the footer as well on purpose: somebody
  // deciding whether to apply reads to the bottom of a page first, and the
  // footer is where a "work here" link is looked for. `highlight` is what
  // the Footer renders in accent-soft, so it is findable in a column of six.
  { href: ROUTES.JOIN_TEAM, label: "Join Our Team", highlight: true },
  { href: ROUTES.STUDENT_PORTAL, label: "Daily Drill Sandbox" },
  { href: ROUTES.STORE, label: "The Cool Nerdz Shop" },
  { href: ROUTES.FAQ, label: "Frequently Asked Questions" },
];

export const GOVERNANCE_BADGES = [
  "NCAA Bylaws Certified",
  "FERPA & COPPA Secure",
  "IP Trademark Compliant",
];

/** @deprecated Unused leftover from the removed theme toggle. */
export const THEME_STORAGE_KEY = "ttl_theme";
