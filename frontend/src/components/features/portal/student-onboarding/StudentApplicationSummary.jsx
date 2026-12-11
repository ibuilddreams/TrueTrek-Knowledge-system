"use client";

import {
  BadgeCheck,
  Cake,
  Check,
  Clock3,
  ExternalLink,
  FileText,
  GraduationCap,
  HeartHandshake,
  Target,
  UserRound,
  Users,
  Video,
  X,
} from "lucide-react";
import {
  AGE_OF_MAJORITY,
  COMMITMENT_OPTIONS,
  CONDUCT_COMMITMENTS,
  SCHOOL_TYPE_OPTIONS,
  verificationScript,
} from "@/constants/studentOnboarding";
import { usStateName } from "@/data/usStates";
import { formatDate, formatDateTime } from "@/lib/adminFormatters";
import StudentDocumentRow from "./StudentDocumentRow";
import StudentGuardianRow from "./StudentGuardianRow";

/** A titled band, with the count of what is in it where there is a count. */
function Section({ icon: Icon, title, count, children }) {
  return (
    <section className="border-t border-cn-p-line pt-5 first:border-t-0 first:pt-0">
      <div className="mb-3 flex items-center gap-2.5">
        <span className="grid h-7 w-7 flex-none place-items-center rounded-lg bg-cn-p-soft text-cn-p-soft-ink">
          <Icon className="h-[15px] w-[15px]" />
        </span>
        <h4 className="text-[13px] font-bold tracking-[-0.01em] text-cn-p-ink">{title}</h4>
        {count !== undefined && (
          <span className="rounded-full bg-cn-p-page px-2 py-0.5 text-[11px] font-semibold text-cn-p-ink-2">
            {count}
          </span>
        )}
      </div>
      {children}
    </section>
  );
}

/** A short answer, in the grid of short answers. */
function Fact({ label, children, wide = false }) {
  return (
    <div className={`min-w-0 ${wide ? "sm:col-span-2" : ""}`}>
      <dt className="text-[11px] font-semibold tracking-[0.04em] text-cn-p-ink-2 uppercase">
        {label}
      </dt>
      <dd className="mt-0.5 text-sm leading-relaxed font-light break-words whitespace-pre-wrap text-cn-p-ink">
        {children}
      </dd>
    </div>
  );
}

function EmptyNote({ children }) {
  return (
    <p className="rounded-xl border border-dashed border-cn-p-line bg-cn-p-page px-4 py-5 text-center text-sm font-light text-cn-p-ink-2">
      {children}
    </p>
  );
}

/**
 * One thing that was or was not agreed to.
 *
 * `at` is optional, because not everything this renders is a signature with a
 * moment behind it — "the adult attached their ID" is a state of the
 * application rather than something stamped — and `missingLabel` goes with
 * it, so a chip that is not a declaration does not read "not signed".
 */
function DeclarationChip({
  label,
  accepted,
  at = null,
  missingLabel = " not signed",
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs ${
        accepted
          ? "border-cn-p-accent-soft bg-cn-p-ok-bg text-cn-p-accent"
          : "border-cn-p-line bg-cn-p-page text-cn-p-ink-2"
      }`}
    >
      {accepted ? <Check className="h-3.5 w-3.5" /> : <X className="h-3.5 w-3.5" />}
      {label}
      {accepted && at ? ` · ${formatDateTime(at)}` : accepted ? "" : missingLabel}
    </span>
  );
}

function labelFor(options, value) {
  return options.find((option) => option.value === value)?.label || "—";
}

/**
 * Everything a student application says, rendered once.
 *
 * Four screens show this: the applicant's review step before they submit, the
 * read-only panel they see while it is with the review team, the banner inside
 * their portal, and the admin's review modal. They are deliberately the same
 * component — a reviewer approving something laid out differently from what
 * the applicant sent is how a detail goes missing. That is the rule
 * `ApplicationSummary` set for the teacher application, and this is its third
 * sibling rather than a generalisation of it, because what the three ask for
 * genuinely differs.
 *
 * The guardians and the documents are the **same rich rows on every one of
 * those screens**, rather than a plain list for the applicant and openable
 * rows for the reviewer: an applicant who cannot open their own upload cannot
 * tell they attached last year's report card by mistake, which is exactly the
 * error this review then has to catch.
 *
 * **The age leads, and the guardian band says which of the two cases it is.**
 * That is the one fact this application has that neither sibling does, and
 * everything else about how it should be read follows from it — since Dec
 * 2026 it decides *which half of the identity evidence the application
 * carries*. A minor's sits on the adult behind them (their own confirmation,
 * their own photo ID, their own note) and the document section is empty
 * because nothing was asked for; an adult's is their own government ID and
 * the guardian section is empty for the same reason. Both bands say which of
 * the two they are rather than showing an empty box either way.
 *
 * The identity block prints the **code beside the video**, because the code is
 * what makes the video evidence. The commitment block prints the **six lines
 * in full** beside the fact that they were accepted, for the same reason:
 * "declaration signed" tells a reviewer nothing about what was signed.
 */
export default function StudentApplicationSummary({ application }) {
  const guardians = application.guardians || [];
  const documents = application.documents || [];
  const goals = application.goals || [];
  const isMinor = application.is_minor !== false;

  return (
    <div className="space-y-5">
      <Section icon={UserRound} title="About them">
        <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
          <Fact label="Date of birth">
            <span className="inline-flex items-center gap-1.5">
              <Cake className="h-3.5 w-3.5 shrink-0 text-cn-p-ink-2" />
              {application.date_of_birth
                ? formatDate(application.date_of_birth)
                : "—"}
            </span>
          </Fact>
          <Fact label="Age">
            {application.age === null || application.age === undefined ? (
              "—"
            ) : (
              <span className="inline-flex flex-wrap items-center gap-2">
                {application.age}
                <span
                  className={`rounded border px-2 py-0.5 text-[10px] ${
                    isMinor
                      ? "border-cn-p-soft bg-cn-p-soft text-cn-p-soft-ink"
                      : "border-cn-p-line bg-cn-p-page text-cn-p-ink-2"
                  }`}
                >
                  {isMinor
                    ? `Under ${AGE_OF_MAJORITY} — guardian required`
                    : `${AGE_OF_MAJORITY} or over`}
                </span>
              </span>
            )}
          </Fact>
          <Fact label="About" wide>
            {application.about || "—"}
          </Fact>
          <Fact label="Where they are">
            {[
              application.city,
              usStateName(application.state),
              application.country,
            ]
              .filter(Boolean)
              .join(", ") || "—"}
          </Fact>
          <Fact label="Their phone">{application.phone_number || "—"}</Fact>
        </dl>
      </Section>

      <Section icon={GraduationCap} title="School">
        <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
          <Fact label="School">{application.school_name || "—"}</Fact>
          <Fact label="Kind of school">
            {application.school_type_display ||
              labelFor(SCHOOL_TYPE_OPTIONS, application.school_type)}
          </Fact>
          <Fact label="Grade or level">
            {application.grade_level_display || "—"}
          </Fact>
          <Fact label="Expects to finish">
            {application.expected_graduation_year || "—"}
          </Fact>
          <Fact label="Focused on" wide>
            {application.current_focus || "—"}
          </Fact>
        </dl>
      </Section>

      <Section icon={Target} title="Why they're applying">
        <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
          <Fact label="Hoping to work on">
            {application.interest_pathway || "—"}
          </Fact>
          <Fact label="Time they can give">
            <span className="inline-flex items-center gap-1.5">
              <Clock3 className="h-3.5 w-3.5 shrink-0 text-cn-p-ink-2" />
              {application.weekly_commitment_display ||
                labelFor(COMMITMENT_OPTIONS, application.weekly_commitment)}
            </span>
          </Fact>
          <Fact label="Goals" wide>
            {goals.length ? (
              <div className="flex flex-wrap gap-1.5">
                {goals.map((goal) => (
                  <span
                    key={goal}
                    className="inline-flex items-center rounded-full border border-cn-p-line bg-cn-p-page px-2.5 py-1 text-xs text-cn-p-ink"
                  >
                    {goal}
                  </span>
                ))}
              </div>
            ) : (
              "—"
            )}
          </Fact>
          <Fact label="Why they're applying" wide>
            {application.personal_statement || "—"}
          </Fact>
        </dl>
      </Section>

      <Section icon={Users} title="Parent or guardian" count={guardians.length}>
        <div className="space-y-3">
          {isMinor && (
            <DeclarationChip
              label="Guardian agreed"
              accepted={application.guardian_consent_accepted}
              at={application.guardian_consent_accepted_at}
            />
          )}
          {isMinor && (
            <DeclarationChip
              label="Adult confirmed their own ID"
              accepted={Boolean(application.has_verified_guardian)}
              missingLabel=" — not yet"
            />
          )}
          {guardians.length ? (
            <ul className="space-y-2.5">
              {guardians.map((guardian) => (
                <StudentGuardianRow key={guardian.id} guardian={guardian} readOnly />
              ))}
            </ul>
          ) : (
            <EmptyNote>
              {isMinor
                ? "No parent or guardian added yet — one is required for an applicant under " +
                  `${AGE_OF_MAJORITY}.`
                : `Nobody added. This applicant is ${AGE_OF_MAJORITY} or over, so none is required.`}
            </EmptyNote>
          )}
        </div>
      </Section>

      <Section
        icon={FileText}
        title={isMinor ? "Documents" : "Government ID"}
        count={documents.length}
      >
        {documents.length ? (
          <ul className="space-y-2.5">
            {documents.map((document) => (
              <StudentDocumentRow key={document.id} document={document} readOnly />
            ))}
          </ul>
        ) : (
          // Which of the two this is matters: an empty section is a missing
          // requirement on an adult's application and simply does not apply
          // on a minor's, where the adult above carries the ID.
          <EmptyNote>
            {isMinor
              ? `Nothing attached, and nothing is asked for — an applicant under ${AGE_OF_MAJORITY} sends no documents of their own.`
              : "No government ID attached yet."}
          </EmptyNote>
        )}
      </Section>

      <Section icon={BadgeCheck} title="Identity check">
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-cn-p-line bg-cn-p-page px-3 py-1.5 text-xs text-cn-p-ink">
              <BadgeCheck className="h-3.5 w-3.5 text-cn-p-accent" />
              Code:{" "}
              <strong className="font-semibold tracking-wider">
                {application.verification_code || "—"}
              </strong>
            </span>
            <DeclarationChip
              label="Identity declaration"
              accepted={application.identity_declaration_accepted}
              at={application.identity_declaration_accepted_at}
            />
          </div>

          {application.verification_video_url ? (
            <div className="overflow-hidden rounded-xl border border-cn-p-line bg-cn-p-page">
              <div className="flex items-center justify-between gap-3 border-b border-cn-p-line px-4 py-2.5">
                <p className="flex min-w-0 items-center gap-1.5 text-[11px] font-semibold tracking-[0.08em] text-cn-p-ink-2 uppercase">
                  <Video className="h-3.5 w-3.5 shrink-0" />
                  <span className="truncate">
                    {application.verification_video_name || "Verification video"}
                  </span>
                </p>
                <a
                  href={application.verification_video_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-cn-p-line px-2.5 py-1.5 text-[11px] font-semibold tracking-[0.06em] text-cn-p-ink-2 uppercase transition hover:border-cn-p-accent hover:text-cn-p-accent"
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                  New tab
                </a>
              </div>
              <video
                src={application.verification_video_url}
                controls
                preload="metadata"
                className="max-h-[320px] w-full bg-cn-p-ink"
              />
              <p className="border-t border-cn-p-line px-4 py-2.5 text-[11px] leading-relaxed text-cn-p-ink-2">
                <span className="font-semibold text-cn-p-ink-2">Listen for: </span>&ldquo;
                {verificationScript(
                  application.student?.name,
                  application.verification_code,
                )}
                &rdquo;
              </p>
            </div>
          ) : (
            <EmptyNote>No verification video yet.</EmptyNote>
          )}
        </div>
      </Section>

      <Section icon={HeartHandshake} title="How we treat each other here">
        <div className="space-y-3">
          <DeclarationChip
            label="Community commitment"
            accepted={application.conduct_declaration_accepted}
            at={application.conduct_declaration_accepted_at}
          />
          {/* The commitments themselves, not just the fact one was ticked —
              "declaration signed" tells a reviewer nothing about what was
              signed. */}
          <ol className="m-0 grid list-none gap-2 p-0">
            {CONDUCT_COMMITMENTS.map((commitment, index) => (
              <li
                key={commitment}
                className="flex items-start gap-3 rounded-xl border border-cn-p-line bg-cn-p-page p-3"
              >
                <span
                  className={`grid h-5 w-5 flex-none place-items-center rounded-full text-[10px] font-bold ${
                    application.conduct_declaration_accepted
                      ? "bg-cn-p-accent text-white"
                      : "border-[1.5px] border-cn-p-line text-cn-p-muted"
                  }`}
                >
                  {index + 1}
                </span>
                <span className="min-w-0 text-[12px] leading-relaxed font-light text-cn-p-ink-2">
                  {commitment}
                </span>
              </li>
            ))}
          </ol>
        </div>
      </Section>
    </div>
  );
}
