/**
 * The Brand Kit builder's client-side wording and shared reads.
 *
 * Held here rather than fetched for the same reason `lib/courseDeliveryMode.js`
 * holds the delivery-mode copy: these are labels a reader sees, with no
 * server-side counterpart, and three screens (the student's kit, the student's
 * history list and the admin queue) have to spell them the same way.
 *
 * The *questions* are the opposite case and deliberately not here — they live
 * on the server, because the form, its validation and the prompt built from it
 * must not drift apart.
 */

/** `BrandKit.IntroStatus`, as the two portals say it. */
export const INTRO_STATUS_LABELS = {
  NOT_SHARED: "Not shared",
  REQUESTED: "Introduction requested",
  IN_REVIEW: "With the team",
  INTRODUCED: "Introductions made",
  DECLINED: "Not taken forward",
};

/** Tones for `PortalPill`. A request waiting on us is `warn`, not `bad`. */
export const INTRO_STATUS_TONES = {
  NOT_SHARED: "neutral",
  REQUESTED: "warn",
  IN_REVIEW: "warn",
  INTRODUCED: "ok",
  DECLINED: "neutral",
};

/** The four an admin can move a request to. NOT_SHARED is the student's own
 *  starting state and is never something the team chooses. */
export const ADMIN_INTRO_STATUSES = ["REQUESTED", "IN_REVIEW", "INTRODUCED", "DECLINED"];

export const INTRO_STATUS_OPTIONS = ADMIN_INTRO_STATUSES.map((value) => ({
  value,
  label: INTRO_STATUS_LABELS[value],
}));

const WORKING_STATUSES = new Set(["PENDING", "PROCESSING"]);

/**
 * Which of the four things the screen is looking at.
 *
 * One read rather than a chain of status comparisons in each component,
 * because the kit, its review and its sponsor matches are three rows that move
 * one after another and every panel asks the same question of them.
 */
export function kitStage(kit) {
  if (!kit) return "empty";
  if (WORKING_STATUSES.has(kit.status)) return "building";
  if (kit.status === "FAILED") return "failed";
  if (kit.review && WORKING_STATUSES.has(kit.review.status)) return "reviewing";
  return "ready";
}

export function isMatchRunWorking(run) {
  return Boolean(run) && WORKING_STATUSES.has(run.status);
}

/**
 * Per-field errors out of a rejected `POST /brand-kits/`.
 *
 * The envelope puts DRF's error dict at `data.data`, and because the
 * questionnaire is validated inside the serializer's `answers` field, the
 * per-question errors sit one level further down — see
 * `common/exceptions.custom_exception_handler`.
 */
export function kitFieldErrors(error) {
  const nested = error?.data?.data?.answers;
  if (!nested || typeof nested !== "object" || Array.isArray(nested)) return {};

  return Object.fromEntries(
    Object.entries(nested)
      .map(([key, value]) => [key, Array.isArray(value) ? value[0] : value])
      .filter(([, value]) => typeof value === "string" && value),
  );
}

/** The id of the first step holding one of `errors`, or null. */
export function stepWithError(steps, errors) {
  const keys = new Set(Object.keys(errors || {}));
  if (keys.size === 0) return null;
  const step = (steps || []).find((entry) =>
    entry.fields.some((field) => keys.has(field.key)),
  );
  return step ? step.id : null;
}

/** The palette's fallback accent, matching `kit_document.FALLBACK_ACCENT`. */
export const FALLBACK_ACCENT = "#1D4ED8";

function expandHex(value) {
  const raw = String(value || "").trim().replace(/^#/, "");
  if (raw.length === 3) return raw.split("").map((ch) => ch + ch).join("");
  return raw.length === 6 ? raw : "";
}

function relativeLuminance(hex) {
  const raw = expandHex(hex);
  if (!raw) return 1;
  const [r, g, b] = [0, 2, 4].map((index) => parseInt(raw.slice(index, index + 2), 16) / 255);
  return 0.299 * r + 0.587 * g + 0.114 * b;
}

/**
 * The darkest colour in a kit's palette that white type can sit on.
 *
 * Mirrors `brand_validator/kit_document.py::pick_accent`, including its 0.55
 * luminance gate, so the masthead on screen is the colour the downloaded PDF
 * prints — change one and the other needs the same edit, or a student checks
 * a navy page and sends a red one.
 */
export function pickKitAccent(palette) {
  const readable = (palette || [])
    .filter((entry) => entry && expandHex(entry.hex))
    .map((entry) => ({ hex: `#${expandHex(entry.hex)}`, lum: relativeLuminance(entry.hex) }))
    .filter((entry) => entry.lum <= 0.55)
    .sort((a, b) => a.lum - b.lum);

  return readable.length > 0 ? readable[0].hex.toUpperCase() : FALLBACK_ACCENT;
}
