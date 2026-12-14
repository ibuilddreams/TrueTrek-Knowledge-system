"use client";

import {
  BadgeCheck,
  Check,
  ExternalLink,
  FileText,
  Globe,
  Link2,
  ShieldCheck,
  UserRound,
  Video,
  X,
} from "lucide-react";
import {
  QUALIFICATION_OPTIONS,
  usStateName,
  verificationScript,
} from "@/constants/teacherOnboarding";
import { formatDateTime } from "@/lib/adminFormatters";
import CredentialRow from "./CredentialRow";
import TeachingPlatformRow from "./TeachingPlatformRow";

/**
 * A titled band, with the count of what is in it where there is a count.
 *
 * The summary used to be one flat run of label/value pairs separated by
 * hairlines, which reads as a database dump: eleven fields of equal weight,
 * no way to find the documents without scrolling past the prose. Four bands
 * match the four things the application actually asks for, which is also what
 * a reviewer triages on (`EvidenceStrip`), so the applicant's copy and the
 * reviewer's copy are organised the same way.
 */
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
      <dd className="mt-1 min-w-0 text-sm leading-relaxed font-light break-words text-cn-p-ink [overflow-wrap:anywhere] whitespace-pre-wrap">
        {children}
      </dd>
    </div>
  );
}

function qualificationLabel(value) {
  return QUALIFICATION_OPTIONS.find((option) => option.value === value)?.label || "—";
}

/**
 * Everything an application says, rendered once.
 *
 * Four screens show this: the teacher's review step before they submit, the
 * read-only panel they see while it is with the review team, the banner
 * inside their portal, and the admin's review modal. They are deliberately
 * the same component — a reviewer approving something laid out differently
 * from what the applicant sent is how a detail goes missing.
 *
 * The teaching places and the documents are the **same rich rows on every one
 * of those screens**, rather than a plain list for the applicant and openable
 * rows for the reviewer. There used to be a `withDocuments` flag drawing that
 * line, and it was the wrong line: an applicant who cannot open their own
 * upload cannot tell they attached last year's resume by mistake, which is
 * exactly the error this review then has to catch.
 *
 * The identity block prints the **code beside the video** rather than the
 * video alone, because the code is what makes the video evidence: the
 * reviewer's job is to hear this application's own code said by the face on
 * screen, which a clip recorded for anything else cannot contain.
 */
export default function ApplicationSummary({ application }) {
  const platforms = application.teaching_platforms || [];
  const currentPlatforms = platforms.filter((platform) => platform.is_current);
  const credentials = application.credentials || [];
  const expertise = application.expertise || [];

  // Keyed by what each link *is*, never by the URL: an applicant who pastes
  // the same address into two of the three fields is ordinary, and React
  // refuses two children sharing a key by dropping one of them.
  const links = [
    { label: "LinkedIn", url: application.linkedin_url },
    { label: "Website", url: application.portfolio_url },
    { label: "Teaching video", url: application.public_video_url },
  ].filter((link) => Boolean(link.url));

  return (
    <div className="space-y-5">
      <Section icon={UserRound} title="About you">
        <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
          <Fact label="Headline" wide>
            {application.headline || "—"}
          </Fact>
          <Fact label="About" wide>
            {application.bio || "—"}
          </Fact>
          <Fact label="Where they are">
            {[usStateName(application.state), application.country]
              .filter(Boolean)
              .join(", ") || "—"}
          </Fact>
          <Fact label="Highest qualification">
            {qualificationLabel(application.highest_qualification)}
          </Fact>
          <Fact label="Years of teaching">
            {application.years_of_experience ?? "—"}
          </Fact>
          <Fact label="Subjects" wide>
            {expertise.length ? (
              <div className="flex flex-wrap gap-1.5">
                {expertise.map((subject) => (
                  <span
                    key={subject}
                    className="inline-flex items-center rounded-full border border-cn-p-line bg-cn-p-page px-2.5 py-1 text-xs text-cn-p-ink"
                  >
                    {subject}
                  </span>
                ))}
              </div>
            ) : (
              "—"
            )}
          </Fact>
          <Fact label="Teaching approach" wide>
            {application.teaching_statement || "—"}
          </Fact>
        </dl>

        {links.length > 0 && (
          <div className="mt-4 flex flex-col gap-1.5 rounded-xl border border-cn-p-line bg-cn-p-page p-3">
            {links.map(({ label, url }) => (
              <a
                key={label}
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex min-w-0 items-center gap-2 text-xs text-cn-p-accent transition hover:text-cn-p-accent-hover"
              >
                <Link2 className="h-3.5 w-3.5 shrink-0" />
                <span className="w-24 shrink-0 font-semibold text-cn-p-ink-2">{label}</span>
                <span className="min-w-0 flex-1 truncate">{url}</span>
                <ExternalLink className="h-3 w-3 shrink-0 opacity-60" />
              </a>
            ))}
          </div>
        )}
      </Section>

      <Section
        icon={Globe}
        title="Where you teach now"
        count={`${currentPlatforms.length} of ${platforms.length}`}
      >
        {platforms.length ? (
          <ul className="space-y-2.5">
            {platforms.map((platform) => (
              <TeachingPlatformRow key={platform.id} platform={platform} readOnly />
            ))}
          </ul>
        ) : (
          <EmptyNote>No teaching places listed yet.</EmptyNote>
        )}
      </Section>

      <Section icon={FileText} title="Documents" count={credentials.length}>
        {credentials.length ? (
          <ul className="space-y-2.5">
            {credentials.map((credential) => (
              <CredentialRow key={credential.id} credential={credential} readOnly />
            ))}
          </ul>
        ) : (
          <EmptyNote>No degree certificate or resume attached yet.</EmptyNote>
        )}
      </Section>

      <Section icon={ShieldCheck} title="Identity check">
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-cn-p-line bg-cn-p-page px-3 py-1.5 text-xs text-cn-p-ink">
              <BadgeCheck className="h-3.5 w-3.5 text-cn-p-accent" />
              Code:{" "}
              <strong className="font-semibold tracking-wider">
                {application.verification_code || "—"}
              </strong>
            </span>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs ${
                application.identity_declaration_accepted
                  ? "border-cn-p-accent-soft bg-cn-p-ok-bg text-cn-p-accent"
                  : "border-cn-p-line bg-cn-p-page text-cn-p-ink-2"
              }`}
            >
              {application.identity_declaration_accepted ? (
                <Check className="h-3.5 w-3.5" />
              ) : (
                <X className="h-3.5 w-3.5" />
              )}
              Declaration
              {application.identity_declaration_accepted_at
                ? ` · ${formatDateTime(application.identity_declaration_accepted_at)}`
                : " not signed"}
            </span>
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
                <span className="font-semibold text-cn-p-ink-2">Listen for: </span>“
                {verificationScript(
                  application.teacher?.name,
                  application.verification_code,
                )}
                ”
              </p>
            </div>
          ) : (
            <EmptyNote>No verification video yet.</EmptyNote>
          )}
        </div>
      </Section>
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
