// The United States, and its states, written down once.
//
// Four surfaces ask somebody where they are — the store checkout, the student
// application's profile step, and (through them) the address a geocoder fills
// in and the summary a reviewer reads. Before this they asked for a country
// and a region as free text, so one buyer wrote "USA", the next "United
// States of America", a third "us", and the geocoder wrote "GA" over the top
// of whichever of those had been typed. A shipping label and an admin table
// both read worse for it, and neither could be filtered on.
//
// So: one list of states, one spelling of the country, and the two helpers
// that turn whatever is already stored into a value one of these selects can
// actually show. Nothing here refuses an answer — `stateOptions`/
// `countryOptions` carry a value that is not on the list through as its own
// option, which is the rule the grade and pathway selects already follow, so
// an order placed or an application drafted before these dropdowns existed
// never silently shows nothing selected over an answer it really holds.
//
// **A state is stored as its two-letter code** ("GA"), because that is what
// goes on a US shipping label and what `addressLookupService` already resolves
// Google's `administrative_area_level_1` to; the full name is the label the
// person reads. The country is stored as its full name, which is what that
// same resolver returns for `country`.

/** The one spelling of the country this programme stores. */
export const US_COUNTRY_NAME = "United States";

/**
 * The countries a form here may be filled in from.
 *
 * **One, and deliberately a list rather than a constant.** The programme
 * licenses to US schools and everything around it — the clock
 * (`lib/datetime.js`), the phone rule (`lib/phone.js`), the licensing page —
 * is written for that one country, so offering a hundred would collect
 * answers nothing downstream is ready for. It stays an array because the
 * honest change later is adding a line here, not unpicking a hard-coded
 * string out of three forms.
 */
export const COUNTRY_OPTIONS = [US_COUNTRY_NAME];

/** What people write when they mean {@link US_COUNTRY_NAME}. */
const US_COUNTRY_ALIASES = new Set([
  "united states",
  "united states of america",
  "unitedstates",
  "usa",
  "u.s.a.",
  "us",
  "u.s.",
  "america",
]);

/**
 * The fifty states, the District of Columbia, and the five inhabited
 * territories the USPS delivers to — the list a US address form has to offer
 * if it is not going to turn somebody in San Juan away from their own address.
 */
export const US_STATES = [
  { code: "AL", name: "Alabama" },
  { code: "AK", name: "Alaska" },
  { code: "AZ", name: "Arizona" },
  { code: "AR", name: "Arkansas" },
  { code: "CA", name: "California" },
  { code: "CO", name: "Colorado" },
  { code: "CT", name: "Connecticut" },
  { code: "DE", name: "Delaware" },
  { code: "DC", name: "District of Columbia" },
  { code: "FL", name: "Florida" },
  { code: "GA", name: "Georgia" },
  { code: "HI", name: "Hawaii" },
  { code: "ID", name: "Idaho" },
  { code: "IL", name: "Illinois" },
  { code: "IN", name: "Indiana" },
  { code: "IA", name: "Iowa" },
  { code: "KS", name: "Kansas" },
  { code: "KY", name: "Kentucky" },
  { code: "LA", name: "Louisiana" },
  { code: "ME", name: "Maine" },
  { code: "MD", name: "Maryland" },
  { code: "MA", name: "Massachusetts" },
  { code: "MI", name: "Michigan" },
  { code: "MN", name: "Minnesota" },
  { code: "MS", name: "Mississippi" },
  { code: "MO", name: "Missouri" },
  { code: "MT", name: "Montana" },
  { code: "NE", name: "Nebraska" },
  { code: "NV", name: "Nevada" },
  { code: "NH", name: "New Hampshire" },
  { code: "NJ", name: "New Jersey" },
  { code: "NM", name: "New Mexico" },
  { code: "NY", name: "New York" },
  { code: "NC", name: "North Carolina" },
  { code: "ND", name: "North Dakota" },
  { code: "OH", name: "Ohio" },
  { code: "OK", name: "Oklahoma" },
  { code: "OR", name: "Oregon" },
  { code: "PA", name: "Pennsylvania" },
  { code: "RI", name: "Rhode Island" },
  { code: "SC", name: "South Carolina" },
  { code: "SD", name: "South Dakota" },
  { code: "TN", name: "Tennessee" },
  { code: "TX", name: "Texas" },
  { code: "UT", name: "Utah" },
  { code: "VT", name: "Vermont" },
  { code: "VA", name: "Virginia" },
  { code: "WA", name: "Washington" },
  { code: "WV", name: "West Virginia" },
  { code: "WI", name: "Wisconsin" },
  { code: "WY", name: "Wyoming" },
  { code: "AS", name: "American Samoa" },
  { code: "GU", name: "Guam" },
  { code: "MP", name: "Northern Mariana Islands" },
  { code: "PR", name: "Puerto Rico" },
  { code: "VI", name: "U.S. Virgin Islands" },
];

const STATE_BY_KEY = new Map();
US_STATES.forEach((state) => {
  STATE_BY_KEY.set(state.code.toLowerCase(), state);
  STATE_BY_KEY.set(state.name.toLowerCase(), state);
});
// The two spellings a geocoder or a buyer uses for the same place.
STATE_BY_KEY.set("washington dc", STATE_BY_KEY.get("district of columbia"));
STATE_BY_KEY.set("washington, d.c.", STATE_BY_KEY.get("district of columbia"));
STATE_BY_KEY.set("d.c.", STATE_BY_KEY.get("district of columbia"));
STATE_BY_KEY.set("virgin islands", STATE_BY_KEY.get("u.s. virgin islands"));
STATE_BY_KEY.set("united states virgin islands", STATE_BY_KEY.get("u.s. virgin islands"));

/**
 * The stored value for whatever was typed, picked or resolved — a code, a
 * full name or a near miss — or `""` when it is none of them (a Canadian
 * province, say, which is the caller's to keep as it stands rather than ours
 * to discard).
 */
export function normalizeUsState(value) {
  const key = String(value || "").trim().toLowerCase();
  if (!key) return "";
  return STATE_BY_KEY.get(key)?.code || "";
}

/** The name a person reads for a stored state code; the code itself if it is not one of ours. */
export function usStateName(value) {
  const code = normalizeUsState(value);
  if (!code) return String(value || "").trim();
  return US_STATES.find((state) => state.code === code)?.name || code;
}

/**
 * `{value, label}` for a state select, with `current` carried through as its
 * own option when it is not one of ours — a resolved Ontario or an order
 * placed before this list existed stays visible rather than being silently
 * swapped for nothing.
 */
export function stateOptions(current = "") {
  const options = US_STATES.map((state) => ({ value: state.code, label: state.name }));
  const kept = String(current || "").trim();
  if (!kept || normalizeUsState(kept)) return options;
  return [{ value: kept, label: kept }, ...options];
}

/** {@link US_COUNTRY_NAME} for anything that means it; otherwise the trimmed original. */
export function normalizeCountry(value) {
  const trimmed = String(value || "").trim();
  if (!trimmed) return "";
  return US_COUNTRY_ALIASES.has(trimmed.toLowerCase()) ? US_COUNTRY_NAME : trimmed;
}

/** `{value, label}` for a country select, following `stateOptions`' rule about a saved answer. */
export function countryOptions(current = "") {
  const options = COUNTRY_OPTIONS.map((country) => ({ value: country, label: country }));
  const kept = normalizeCountry(current);
  if (!kept || COUNTRY_OPTIONS.includes(kept)) return options;
  return [{ value: kept, label: kept }, ...options];
}
