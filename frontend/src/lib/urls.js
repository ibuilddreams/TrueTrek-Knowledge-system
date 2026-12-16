/**
 * HTTP(S) URLs as this product collects them.
 *
 * Applicants and teachers often paste `linkedin.com/in/you` or `www.site.com`
 * without a scheme. The browser and Django's URLField both refuse that shape,
 * so every URL field used to show "start with http:// or https://". Prefacing
 * a missing scheme with `https://` is what the form should have done instead —
 * the same value, just completable. Already-schemed values are left alone;
 * blank stays blank.
 *
 * The server half is `backend/common/urls.py`. Change one and the other needs
 * the same edit.
 */

/** True when `value` is a non-empty http(s) URL with no spaces. */
export function isHttpUrl(value) {
  return /^https?:\/\/\S+$/i.test(value);
}

/**
 * `value` with a missing scheme filled in as `https://`.
 *
 * Leaves blank alone. Leaves an existing scheme alone (including `http://`).
 * A leading `//` (protocol-relative) becomes `https:`.
 */
export function ensureHttpsUrl(value) {
  const cleaned = String(value ?? "").trim();
  if (!cleaned) return "";
  if (/^[a-z][a-z0-9+.-]*:/i.test(cleaned)) return cleaned;
  if (cleaned.startsWith("//")) return `https:${cleaned}`;
  return `https://${cleaned}`;
}

/**
 * Live typing: as soon as the field has content without a scheme, put
 * `https://` on it. Blank stays blank. Someone mid-typing `http` / `https:`
 * is left alone until the scheme is finished, so we do not turn `http` into
 * `https://http`.
 *
 * Used by `HttpsUrlInput` while the person is typing; `ensureHttpsUrl` still
 * runs on blur/save for a paste that somehow skipped this path.
 */
export function autofillHttpsWhileTyping(value) {
  const raw = String(value ?? "");
  if (!raw.trim()) return "";
  if (/^https?:\/\//i.test(raw)) return raw;
  // Partial scheme — wait until they finish or clear.
  if (/^https?:?\/{0,2}$/i.test(raw.trim())) return raw;
  if (raw.startsWith("//")) return `https:${raw}`;
  return `https://${raw}`;
}
