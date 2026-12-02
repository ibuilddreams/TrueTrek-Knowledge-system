"use client";

import { CertificateArtwork, CertificateSeal } from "./CertificateArtwork";
import { formatCertificateDate } from "./certificateFormat";

/**
 * The certificate face, laid out to the client's printed design.
 *
 * It is a fixed Letter-landscape document: every element sits at a measured
 * coordinate on a 1421 x 1107 artboard, and `globals.css`'s `.cn-cert-*`
 * block scales the whole thing off its own container width -- so the same
 * component is the thumbnail on a card and the sheet that comes out of the
 * printer, with no transform blurring the type and no resize observer.
 * Everything that positions or sizes anything lives in that stylesheet; this
 * file is the content.
 *
 * Four things here are deliberate and easy to undo.
 *
 * **It prints only what the payload carries.** `get_student_certificates`
 * (`backend/enrollments/services.py`) returns the course's title, code,
 * pathway and level, the instructor of record and the date. A certificate is
 * a claim about a person, and a field invented to fill a gap in a layout is a
 * false one -- so the strip under the title is built by filtering, and a
 * course outside the client's pathways simply prints "CEO-101" alone. The
 * design's "[Instructor name]" is the comp's own placeholder: where the
 * backend has no teacher to name, the rule and its caption print with nothing
 * between them rather than with a name nobody can stand behind.
 *
 * **The course title drops its code prefix.** The seeded catalog stores
 * titles as "CEO-101: The Athlete CEO Mindset ...", and the code is already
 * the first thing in the strip below -- printing it twice, once inside the
 * headline, is what the design avoids.
 *
 * **The name and the title shrink rather than wrap.** The artboard gives each
 * one line at a measured size; `scaleStep` steps the size down for a long
 * name so it still fits between the margins, because a two-line name would
 * push the rule under it into the body copy.
 *
 * **The date is the programme's format, not the comp's.** The comp reads
 * "14 November 2026"; this prints "November 14, 2026", because every date in
 * this product goes through `lib/datetime.js` on one fixed locale and one
 * fixed timezone (see CLAUDE.md, "One clock, one date format") and a document
 * that can be printed anywhere is the last place to open a second spelling.
 */

/**
 * Where a certificate can be checked. There is no verification route in this
 * product yet, so this is the address the client's design prints rather than
 * a link that resolves -- when that route is built, `certificateReference`
 * below is the value it should accept, and this is the one line to change.
 */
const VERIFY_HOST = "coolnerdz.com/verify";

export default function CertificateSheet({ certificate, studentName }) {
  const course = certificate.course || {};
  const name = studentName || "";
  const title = stripCodePrefix(course.title, course.code);

  const facts = [course.code, course.pathway, course.level].filter(Boolean);

  return (
    <article className="cn-cert">
      <div className="cn-cert-canvas">
        <CertificateArtwork />

        <div className="cn-cert-frame" />
        <div className="cn-cert-frame-inner" />

        <img
          className="cn-cert-logo"
          src="/images/coolnerdz-wordmark.png"
          alt="Cool Nerdz"
          width={480}
          height={115}
        />

        <p className="cn-cert-row cn-cert-kicker">Certificate of completion</p>
        <div aria-hidden="true" className="cn-cert-divider" />

        <p className="cn-cert-row cn-cert-lede">This is to certify that</p>
        <p
          className="cn-cert-row cn-cert-name"
          style={scaleStep(name.length, 22, 0.012)}
        >
          {name}
        </p>
        <div aria-hidden="true" className="cn-cert-name-rule" />

        <p className="cn-cert-row cn-cert-body">
          has successfully completed all coursework for
        </p>
        <p
          className="cn-cert-row cn-cert-course"
          style={scaleStep(title.length, 52, 0.006)}
        >
          {title}
        </p>
        {facts.length > 0 && (
          <p className="cn-cert-row cn-cert-meta">{facts.join(" · ")}</p>
        )}

        <CertificateSeal />

        <div className="cn-cert-foot cn-cert-foot-left">
          <div aria-hidden="true" className="cn-cert-foot-rule" />
          <p className="cn-cert-foot-value">{certificate.instructor || " "}</p>
          <p className="cn-cert-foot-label">Instructor of record</p>
        </div>

        <div className="cn-cert-foot cn-cert-foot-right">
          <div aria-hidden="true" className="cn-cert-foot-rule" />
          <p className="cn-cert-foot-value">
            {formatCertificateDate(certificate.completed_at)}
          </p>
          <p className="cn-cert-foot-label">Date of completion</p>
        </div>

        <p className="cn-cert-row cn-cert-id">
          Certificate ID {certificateReference(certificate)} · Verify at {VERIFY_HOST}
        </p>
      </div>
    </article>
  );
}

/**
 * Keeps an over-long line on one line by shrinking it, as a CSS custom
 * property the stylesheet multiplies its measured size by.
 *
 * Returning a style object rather than a class is what lets the scale be
 * continuous: Tailwind only compiles class names written literally in the
 * source, so a step per name length would be a dozen dead rules.
 */
function scaleStep(length, limit, perCharacter) {
  if (!length || length <= limit) return undefined;
  const scale = Math.max(0.62, 1 - (length - limit) * perCharacter);
  return { "--cn-cert-scale": scale.toFixed(3) };
}

/**
 * "CEO-101: The Athlete CEO Mindset ..." -> "The Athlete CEO Mindset ...".
 *
 * Only an exact "<code>: " prefix is removed, so a title that happens to
 * start with a colon-separated phrase of its own keeps it.
 */
function stripCodePrefix(title, code) {
  const text = (title || "").trim();
  const prefix = `${(code || "").trim()}:`;
  if (!code || !text.toUpperCase().startsWith(prefix.toUpperCase())) return text;
  return text.slice(prefix.length).trim() || text;
}

/**
 * A stable, quotable identifier for one certificate, derived rather than
 * stored: the year it was issued plus the `CourseProgress` row's own id.
 *
 * It is a reference printed as text and carries no QR -- a scannable code
 * that resolves to nothing is worse on a printed certificate than no code at
 * all. When a verification route is built, this is the value it should take.
 */
function certificateReference(certificate) {
  const issued = certificate.completed_at
    ? new Date(certificate.completed_at)
    : null;
  const year =
    issued && !Number.isNaN(issued.getTime())
      ? issued.getFullYear()
      : new Date().getFullYear();
  return `CN-${year}-${String(certificate.id ?? 0).padStart(7, "0")}`;
}
