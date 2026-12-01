import { formatDateFull } from "@/lib/datetime";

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
 * rather than a bare "YYYY-MM-DD" calendar day.
 *
 * Both the wording and the *day* are pinned (`lib/datetime.js`): the locale
 * was already fixed so two people opening the same certificate could not read
 * two different spellings, and the timezone is now fixed for the stronger
 * version of the same reason — a certificate earned late in the evening must
 * not be dated differently depending on where it is printed.
 */
export function formatCertificateDate(isoString) {
  return formatDateFull(isoString) || "—";
}
