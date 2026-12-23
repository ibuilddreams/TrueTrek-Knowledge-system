// The reassurance every checkout screen shows about card details, written once
// so the surfaces that take a payment — `pathways/PathwayCheckoutModal`,
// `onboarding/PathwayCheckoutStep`, `store/ProductCheckoutModal`,
// `portal/BuyCourseModal` and `pricing/MembershipCheckoutModal` — cannot drift
// into promising different things.
//
// Every line here has to be true of what this app actually does, because what
// a checkout page says about a card is the one claim on it a buyer has no way
// to check.
//
// What it does now is **Stripe hosted Checkout**: pressing the button opens a
// Stripe Checkout Session on the server and sends the browser to the page
// Stripe hosts for it. Nothing about a card is rendered, requested, sent or
// stored by this app — there is no card field left anywhere in it. So the
// promise is the accurate one, and it names Stripe, because "your card never
// reaches us" invites the obvious question of who it does reach.
//
// This replaced the wording the simulated checkout carried, which said the
// card number "never leaves your browser". That was true of a form whose
// fields went nowhere and would have been a lie the moment a real gateway
// arrived — which is why that file said, in as many words, that the wording
// changes with it.

export const CHECKOUT_SECURITY_HEADING = "Your card details are safe";

export const CHECKOUT_SECURITY_NOTE =
  "Payment is handled by Stripe. You finish on Stripe's own secure page, so your card number is never typed into Cool Nerdz and we never see it or store it.";

// For the Store's bag, where the order is written down first and paid for on
// Stripe's page immediately afterwards. Postage is confirmed by email because
// these are made-to-order goods posted from a supplier.
export const CHECKOUT_STORE_NOTE =
  "You finish on Stripe's own secure page — your card number is never typed into Cool Nerdz. Postage is confirmed by email before anything is sent.";

// The line under a button that hands the browser to Stripe. It says so,
// because a page that changes domain without warning is the moment a buyer
// wonders whether they have been sent somewhere they did not mean to go.
export const CHECKOUT_REDIRECT_NOTE =
  "You'll finish on Stripe's secure checkout page, then come straight back here.";
