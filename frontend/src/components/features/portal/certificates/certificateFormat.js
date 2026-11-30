/**
 * Dates as a certificate should carry them.
 *
 * `lib/adminFormatters.formatDate` renders "11/14/2026", which is right for a
 * dense admin table and wrong on a document somebody frames — a formal
 * certificate spells its month out. This is kept beside the certificate
 * components rather than added to the shared formatters so the admin tables
 * keep the compact form they were designed around.
 *
 * `completed_at` is `CourseProgress.updated_at`, a real datetime instant
 * rather than a bare "YYYY-MM-DD" calendar day, so parsing it with `Date` and
 * reading it back in local time is correct here — the day-shift trap that
 * `adminFormatters` warns about applies only to date-only strings.
 *
 * The locale is pinned to "en-US" rather than left to the browser so the
 * printed wording cannot change between two people opening the same
 * certificate.
 */
export function formatCertificateDate(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
  });
}
