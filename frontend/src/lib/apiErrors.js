function firstMessage(value) {
  if (Array.isArray(value) && typeof value[0] === "string") return value[0];
  if (typeof value === "string" && value) return value;
  return null;
}

export function getApiErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  const body = error?.data;
  if (body && typeof body === "object") {
    const fieldErrors = body.data;
    if (fieldErrors && typeof fieldErrors === "object" && !Array.isArray(fieldErrors)) {
      const message = firstMessage(Object.values(fieldErrors)[0]);
      if (message) return message;
    }
    if (typeof body.message === "string" && body.message) return body.message;
  }
  return error?.message || fallback;
}

/**
 * Map DRF/API field errors onto local form keys.
 *
 * `fieldMap` is `{ api_key: formKey }`. Keys with no mapping (and
 * `non_field_errors`) stay out of the returned object so the caller can put
 * a general banner elsewhere — without that, a `first_name` max-length
 * message used to land under the password row as a form-level alert (G-003).
 */
export function getApiFieldErrors(error, fieldMap = {}) {
  const raw = error?.data?.data;
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return {};

  const mapped = {};
  for (const [apiKey, value] of Object.entries(raw)) {
    if (apiKey === "non_field_errors") continue;
    const formKey = fieldMap[apiKey];
    if (!formKey) continue;
    const message = firstMessage(value);
    if (message) mapped[formKey] = message;
  }
  return mapped;
}
