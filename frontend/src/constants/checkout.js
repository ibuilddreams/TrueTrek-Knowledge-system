// The reassurance every checkout screen shows about card details, written once
// so the four surfaces that take a payment (`pathways/PathwayCheckoutModal`,
// `onboarding/PathwayCheckoutStep`, `store/ProductCheckoutModal` and
// `portal/BuyCourseModal`) cannot drift into promising different things.
//
// Every line here has to be true of what this app actually does, because what a
// checkout page says about a card is the one claim on it a buyer has no way to
// check. There is **no payment gateway** behind any of these screens: the card
// fields are a simulation, what is typed into them lives in React state and is
// never put in a request, and nothing about a card is written to a database. So
// the promise made here is the stronger and narrower one — it never leaves the
// browser — rather than the "encrypted in transit, stored with our processor"
// line a real gateway would print. When a gateway does arrive this wording
// changes with it, instead of being left standing as a claim nobody kept.

export const CHECKOUT_SECURITY_HEADING = "Your card details are safe";

export const CHECKOUT_SECURITY_NOTE =
  "This page runs over an encrypted connection, and your card number never leaves your browser — we don't send it anywhere, and we don't keep your credit card information on file.";

// For a checkout that asks for no card at all (the merchandise store, where the
// shop confirms postage and takes payment by email afterwards).
export const CHECKOUT_NO_CARD_NOTE =
  "This page runs over an encrypted connection, and we never ask for card details here — so there are none for us to keep. Placing the order reserves it; we email you to confirm postage and take payment before anything is sent.";

// For a checkout whose only payment control is a stored-method picker (the
// portal's course purchase), where there is no card field to reassure about but
// a buyer is still being asked to pay.
export const CHECKOUT_NO_CARD_STORED_NOTE =
  "This page runs over an encrypted connection, and we don't keep your credit card information.";
