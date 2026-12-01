"use client";

import { formatCertificateDate } from "./certificateFormat";

/**
 * The certificate face — "Option B / Masthead" from the approved design pack.
 *
 * Structure: a full-bleed cobalt masthead, the recipient's name set large and
 * left (the one thing the document is actually about), a square score plate
 * beside it, then two hairline-separated strips — the facts, then the issuer.
 *
 * Two things about this component are deliberate and easy to undo.
 *
 * **It renders only what the payload actually carries.** `get_student_certificates`
 * (`backend/enrollments/services.py`) returns the course's title, code and
 * category, the completion percentage and the date — and nothing else. The
 * printed design also showed a pathway, a grade band, a module count, two
 * signatures and a verification QR; none of those exist on this endpoint, so
 * none of them is drawn. A certificate is a claim about a person, and a field
 * invented to fill a gap in a layout is a false one. `facts` is built by
 * filtering, so a course with no code or no category closes the gap instead of
 * printing an empty column.
 *
 * **It is fluid, not a fixed 1056×816 sheet.** The design is laid out for
 * Letter landscape, but this renders in a dialog that also has to work on a
 * phone, so the proportions are reproduced with responsive type and a stacking
 * body rather than a scaled fixed-size canvas. The paper size is asserted at
 * print time instead, by the `@page` rule in `CertificateModal`.
 */
export default function CertificateSheet({ certificate, studentName }) {
  const course = certificate.course || {};
  const score = Number(certificate.completion_percentage);
  const hasScore = Number.isFinite(score);

  const facts = [
    course.code ? { label: "Course code", value: course.code } : null,
    course.category ? { label: "Category", value: course.category } : null,
    { label: "Issued", value: formatCertificateDate(certificate.completed_at) },
  ].filter(Boolean);

  // Tailwind only sees class names written literally in the source, so these
  // are two whole strings rather than an interpolated column count.
  const factColumns =
    facts.length === 3 ? "sm:grid-cols-3" : "sm:grid-cols-2";

  return (
    <article
      // `print-color-adjust: exact` is load-bearing rather than a nicety. The
      // masthead is a solid cobalt block carrying white text, and browsers
      // drop background fills from print output unless the user happens to
      // tick "Background graphics" — which would print this certificate with
      // an invisible wordmark and an invisible heading on a white band. This
      // forces the fill and is honoured by Chrome, Safari and Firefox.
      style={{ printColorAdjust: "exact", WebkitPrintColorAdjust: "exact" }}
      className="overflow-hidden rounded-cn-p border border-cn-p-line bg-white print:rounded-none print:border-0"
    >
      {/* The right padding clears the dialog's close button, which is
          positioned over this corner. At phone width the button covers the
          sheet's rightmost 40px, which without this sits on top of the
          "Certificate of completion" label. */}
      <div className="flex items-center justify-between gap-4 bg-cn-p-accent py-6 pr-14 pl-7 sm:gap-6 sm:px-10 sm:py-8">
        <img
          src="/images/coolnerdz-wordmark-white.png"
          alt="Cool Nerdz"
          width={480}
          height={115}
          className="h-6 w-auto object-contain sm:h-8"
        />
        <div className="text-right">
          <p className="text-[10px] font-bold tracking-[0.2em] text-white uppercase sm:text-xs sm:tracking-[0.24em]">
            Certificate of completion
          </p>
          <p className="mt-1.5 text-xs font-medium text-[#e6ebfd]">
            Cool Nerdz Academy
          </p>
        </div>
      </div>

      <div data-certificate-body className="px-7 py-7 sm:px-10 sm:py-9">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-start sm:gap-9">
          <div className="min-w-0 flex-1">
            <p className="text-xs font-bold tracking-[0.18em] text-cn-p-ink-2 uppercase">
              Awarded to
            </p>
            <p className="mt-2 text-[32px] leading-[1.05] font-extrabold tracking-[-0.03em] text-cn-p-ink sm:text-[44px] lg:text-[52px]">
              {studentName}
            </p>
            <div
              aria-hidden="true"
              className="mt-4 h-[3px] w-[140px] bg-cn-p-accent"
            />
            <p className="mt-5 text-sm text-cn-p-ink-2 sm:text-base">
              has completed all coursework, assignments and quizzes for
            </p>
            <p className="mt-2 text-lg leading-snug font-bold text-balance text-cn-p-ink sm:text-2xl">
              {course.title}
            </p>
          </div>

          {hasScore && (
            <div className="flex flex-none flex-col items-center justify-center gap-2 bg-cn-p-soft px-6 py-6 sm:aspect-square sm:w-[180px] lg:w-[200px]">
              <p className="text-xs font-bold tracking-[0.16em] text-cn-p-soft-ink uppercase">
                Final score
              </p>
              <p className="text-[44px] leading-none font-extrabold tracking-[-0.03em] text-cn-p-soft-ink sm:text-[52px]">
                {Math.round(score)}%
              </p>
            </div>
          )}
        </div>

        <dl
          className={`mt-8 grid grid-cols-2 gap-5 border-t border-cn-p-line pt-5 ${factColumns}`}
        >
          {facts.map((fact) => (
            <div key={fact.label}>
              <dt className="text-xs font-bold tracking-[0.14em] text-cn-p-muted uppercase">
                {fact.label}
              </dt>
              <dd className="mt-1.5 text-sm font-semibold text-cn-p-ink">
                {fact.value}
              </dd>
            </div>
          ))}
        </dl>

        <div
          data-certificate-footer
          className="mt-6 flex flex-wrap items-end justify-between gap-x-6 gap-y-3 border-t border-cn-p-line pt-5"
        >
          <div>
            <div aria-hidden="true" className="h-px w-[180px] bg-cn-p-ink" />
            <p className="mt-2 text-xs font-bold tracking-[0.14em] text-cn-p-muted uppercase">
              Issued by Cool Nerdz Academy
            </p>
          </div>
          <p className="text-xs tracking-[0.06em] text-cn-p-muted">
            Reference {certificateReference(certificate)}
          </p>
        </div>
      </div>
    </article>
  );
}

/**
 * A stable, quotable identifier for one certificate, derived rather than
 * stored: the year it was issued plus the `CourseProgress` row's own id.
 *
 * It is labelled "Reference", never "Verify", and carries no QR — there is no
 * public verification route in this product yet, and a scannable code that
 * resolves to nothing is worse on a printed certificate than no code at all.
 * When that route is built, this is the value it should accept.
 */
function certificateReference(certificate) {
  const issued = certificate.completed_at
    ? new Date(certificate.completed_at)
    : null;
  const year =
    issued && !Number.isNaN(issued.getTime())
      ? issued.getFullYear()
      : new Date().getFullYear();
  return `CN-${year}-${String(certificate.id ?? 0).padStart(6, "0")}`;
}
