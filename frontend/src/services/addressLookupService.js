// Street-address lookup for the Store checkout.
//
// This is the one place in `services/` that talks to neither `backendClient`
// nor `apiClient`: there is no address data in our own database to look a
// street up in, so the request goes straight from the buyer's browser to a
// geocoder. It lives here anyway, because `services/` is where this app makes
// HTTP calls and a lookup hidden in a component is a lookup nobody finds.
//
// **Two providers, one rule.** Google Places is used when
// `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` is set and Photon (komoot's geocoder over
// OpenStreetMap) when it is not — never both, never a race between them. The
// fallback is what keeps the feature from being dead on a deployment that has
// configured nothing: Photon needs no key, no billing account and no console,
// so a fresh checkout suggests addresses the moment it is served. Google is
// worth the key when there is one, because this is a US programme shipping to
// US addresses and OpenStreetMap's house-number coverage there is patchy —
// which is also why **a suggestion is never required**. Every field this fills
// stays typed-in-able, and a buyer whose address no geocoder knows is not a
// buyer we refuse.
//
// Nothing but what is typed in the street field is ever sent. The buyer's
// name, email and phone are on the same form and stay on it.

const GOOGLE_KEY = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || "";
const GOOGLE_AUTOCOMPLETE_URL = "https://places.googleapis.com/v1/places:autocomplete";
const GOOGLE_DETAILS_URL = "https://places.googleapis.com/v1/places";
const PHOTON_URL = "https://photon.komoot.io/api/";
// Roughly the lower 48 plus the southern edge of Canada: minLon,minLat,maxLon,maxLat.
const US_BBOX = "-125,24,-66,50";

const MAX_SUGGESTIONS = 6;

export const ADDRESS_LOOKUP_PROVIDER = GOOGLE_KEY ? "google" : "photon";

// Below this a query is a house number and nothing else, which matches half a
// city. The component debounces on top of it.
export const MIN_QUERY_LENGTH = 3;

/**
 * A Places session token groups the keystrokes of one address into a single
 * billable autocomplete session, and is spent by the details call that ends
 * it — so a token is minted per field focus and thrown away on selection,
 * never reused. Photon has no equivalent and ignores it.
 */
export function newLookupSession() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `s-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function emptyAddress() {
  return { address_line1: "", address_line2: "", city: "", state: "", postal_code: "", country: "" };
}

// ---------------------------------------------------------------- Google ---

async function googleSearch(query, { signal, sessionToken }) {
  const response = await fetch(GOOGLE_AUTOCOMPLETE_URL, {
    method: "POST",
    signal,
    headers: {
      "Content-Type": "application/json",
      "X-Goog-Api-Key": GOOGLE_KEY,
    },
    body: JSON.stringify({
      input: query,
      // "address" is the type collection that keeps businesses, parks and bare
      // city names out of a field asking where to post a parcel.
      includedPrimaryTypes: ["address"],
      sessionToken,
    }),
  });
  if (!response.ok) throw new Error(`Places autocomplete failed (${response.status})`);

  const payload = await response.json();
  return (payload?.suggestions || [])
    .map((entry) => entry?.placePrediction)
    .filter((prediction) => prediction?.placeId)
    .slice(0, MAX_SUGGESTIONS)
    .map((prediction) => ({
      provider: "google",
      id: prediction.placeId,
      ref: prediction.placeId,
      primary: prediction.structuredFormat?.mainText?.text || prediction.text?.text || "",
      secondary: prediction.structuredFormat?.secondaryText?.text || "",
    }));
}

function componentOf(components, type, key = "longText") {
  const match = components.find((component) => (component?.types || []).includes(type));
  return (match?.[key] || "").trim();
}

async function googleResolve(suggestion, { signal, sessionToken }) {
  const url = `${GOOGLE_DETAILS_URL}/${encodeURIComponent(suggestion.ref)}?fields=addressComponents`;
  const response = await fetch(url, {
    signal,
    headers: {
      "X-Goog-Api-Key": GOOGLE_KEY,
      ...(sessionToken ? { "X-Goog-Session-Token": sessionToken } : {}),
    },
  });
  if (!response.ok) throw new Error(`Place details failed (${response.status})`);

  const components = (await response.json())?.addressComponents || [];
  const streetNumber = componentOf(components, "street_number");
  const route = componentOf(components, "route");

  return {
    ...emptyAddress(),
    address_line1: [streetNumber, route].filter(Boolean).join(" ") || suggestion.primary,
    address_line2: componentOf(components, "subpremise"),
    city:
      componentOf(components, "locality") ||
      componentOf(components, "postal_town") ||
      componentOf(components, "sublocality_level_1") ||
      componentOf(components, "administrative_area_level_2"),
    // Short on the region ("GA") and long on the country ("United States"):
    // what goes on a US shipping label.
    state: componentOf(components, "administrative_area_level_1", "shortText"),
    postal_code: componentOf(components, "postal_code"),
    country: componentOf(components, "country"),
  };
}

// ---------------------------------------------------------------- Photon ---

function photonFields(properties) {
  // `street` on a house, `name` on a street — but a result carrying neither
  // leaves `name` as the bare house number, and "700 700" is not an address.
  const named = properties.name && properties.name !== properties.housenumber ? properties.name : "";
  const street = properties.street || named || "";
  return {
    ...emptyAddress(),
    address_line1: [properties.housenumber, street].filter(Boolean).join(" ").trim(),
    city: properties.city || properties.town || properties.village || properties.district || properties.county || "",
    state: properties.state || "",
    postal_code: properties.postcode || "",
    country: properties.country || "",
  };
}

function photonLabel(fields, properties) {
  const primary = fields.address_line1 || properties.name || "";
  const secondary = [fields.city, fields.state, fields.postal_code, fields.country]
    .filter(Boolean)
    .join(", ");
  return { primary, secondary };
}

async function photonFetch(query, { signal, bounded }) {
  const params = new URLSearchParams({ q: query, limit: String(MAX_SUGGESTIONS), lang: "en" });
  // Houses and streets only, for the same reason Google is asked for "address".
  params.append("layer", "house");
  params.append("layer", "street");
  if (bounded) params.append("bbox", US_BBOX);

  const response = await fetch(`${PHOTON_URL}?${params.toString()}`, { signal });
  if (!response.ok) throw new Error(`Photon search failed (${response.status})`);
  return (await response.json())?.features || [];
}

async function photonSearch(query, { signal }) {
  // Photon ranks on the name alone and has no idea where the buyer is, so an
  // unbounded "14 peach" answers with six streets in South Africa, the UK and
  // Malaysia and not one in the US. Asking inside the US box first is what
  // makes the common case right; falling back to the whole world when that
  // box is empty is what keeps the rare buyer abroad from being told their
  // own street does not exist. Google is left unbiased by comparison — its
  // autocomplete already ranks on the caller's own location.
  let features = await photonFetch(query, { signal, bounded: true });
  if (features.length === 0) {
    features = await photonFetch(query, { signal, bounded: false });
  }

  return features
    .map((feature, index) => {
      const properties = feature?.properties || {};
      const fields = photonFields(properties);
      const { primary, secondary } = photonLabel(fields, properties);
      // A street line with no letter in it — in any script — is a house
      // number standing on its own, which matches half of every city.
      if (!primary || !/\p{L}/u.test(primary)) return null;
      return {
        provider: "photon",
        id: `${properties.osm_type || "x"}-${properties.osm_id || index}`,
        // Photon answers in full the first time, so there is nothing to fetch
        // on selection and the fields ride along on the suggestion.
        ref: fields,
        primary,
        secondary,
      };
    })
    .filter(Boolean);
}

// ------------------------------------------------------------------- API ---

/**
 * Suggestions for a partially typed street address. Returns `[]` rather than
 * throwing for a query too short to mean anything.
 */
export async function searchAddresses(query, { signal, sessionToken } = {}) {
  const trimmed = (query || "").trim();
  if (trimmed.length < MIN_QUERY_LENGTH) return [];
  if (ADDRESS_LOOKUP_PROVIDER === "google") {
    return googleSearch(trimmed, { signal, sessionToken });
  }
  return photonSearch(trimmed, { signal });
}

/** The form fields behind one suggestion. */
export async function resolveAddress(suggestion, { signal, sessionToken } = {}) {
  if (!suggestion) return emptyAddress();
  if (suggestion.provider === "google") {
    return googleResolve(suggestion, { signal, sessionToken });
  }
  return { ...emptyAddress(), ...(suggestion.ref || {}) };
}
