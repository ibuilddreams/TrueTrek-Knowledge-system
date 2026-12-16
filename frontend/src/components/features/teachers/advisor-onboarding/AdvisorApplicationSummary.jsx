"use client";

import {
  BadgeCheck,
  Building2,
  Check,
  Clock3,
  ExternalLink,
  FileText,
  HeartHandshake,
  Link2,
  ShieldCheck,
  Target,
  UserRound,
  Video,
  X,
} from "lucide-react";
import {
  AVAILABILITY_OPTIONS,
  QUALIFICATION_OPTIONS,
  SAFEGUARDING_COMMITMENTS,
  usStateName,
  verificationScript,
} from "@/constants/advisorOnboarding";
import { formatDateTime } from "@/lib/adminFormatters";
import CredentialRow from "../onboarding/CredentialRow";
import AdvisorPracticeRow from "./AdvisorPracticeRow";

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

function labelFor(options, value) {
  return options.find((option) => option.value === value)?.label || "—";
}

/**
 * Everything an advisor application says, rendered once.
 *
 * Four screens show this: the applicant's review step before they submit, the
 * read-only panel they see while it is with the review team, the banner inside
 * their portal, and the admin's review modal. They are deliberately the same
 * component — a reviewer approving something laid out differently from what
 * the applicant sent is how a detail goes missing. That is the rule
 * `ApplicationSummary` set for the teacher application, and this is its
 * sibling rather than a generalisation of it, because what the two ask for
 * genuinely differs: a seat on the council, places that can be looked up on a
 * register, and a safeguarding commitment.
 *
 * The practices and the documents are the **same rich rows on every one of
 * those screens**, rather than a plain list for the applicant and openable
 * rows for the reviewer: an applicant who cannot open their own upload cannot
 * tell they attached a lapsed licence by mistake, which is exactly the error
 * this review then has to catch.
 *
 * The identity block prints the **code beside the video**, because the code is
 * what makes the video evidence. The safeguarding block prints the
 * **commitments in full** beside the fact that they were accepted, for the
 * same reason: "declaration signed" tells a reviewer nothing about what was
 * signed.
 */
export default function AdvisorApplicationSummary({ application }) {
  const practices = application.practices || [];
  const currentPractices = practices.filter((practice) => practice.is_current);
  const credentials = application.credentials || [];
  const expertise = application.expertise || [];

  // Keyed by what each link *is*, never by the URL: an applicant who pastes
  // the same address into two of the three fields is ordinary, and React
  // refuses two children sharing a key by dropping one of them.
  const links = [
    { label: "LinkedIn", url: application.linkedin_url },
    { label: "Website", url: application.portfolio_url },
    { label: "Speaking video", url: application.public_video_url },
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
          <Fact label="Current role">{application.current_role || "—"}</Fact>
          <Fact label="Where they are now">
            {application.current_organization || "—"}
          </Fact>
          <Fact label="Based in">
            {[usStateName(application.state), application.country]
              .filter(Boolean)
              .join(", ") || "—"}
          </Fact>
          <Fact label="Highest qualification">
            {labelFor(QUALIFICATION_OPTIONS, application.highest_qualification)}
          </Fact>
          <Fact label="Years in field">{application.years_of_experience ?? "—"}</Fact>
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

      <Section icon={Target} title="Speciality">
        <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
          <Fact label="Applying for">
            {application.advisory_category || "—"}
          </Fact>
          <Fact label="Time they can give">
            <span className="inline-flex items-center gap-1.5">
              <Clock3 className="h-3.5 w-3.5 shrink-0 text-cn-p-ink-2" />
              {application.availability_display ||
                labelFor(AVAILABILITY_OPTIONS, application.availability)}
            </span>
          </Fact>
          <Fact label="Topics" wide>
            {expertise.length ? (
              <div className="flex flex-wrap gap-1.5">
                {expertise.map((topic) => (
                  <span
                    key={topic}
                    className="inline-flex items-center rounded-full border border-cn-p-line bg-cn-p-page px-2.5 py-1 text-xs text-cn-p-ink"
                  >
                    {topic}
                  </span>
                ))}
              </div>
            ) : (
              "—"
            )}
          </Fact>
          <Fact label="How they would advise a young person" wide>
            {application.advisory_statement || "—"}
          </Fact>
        </dl>
      </Section>

      <Section
        icon={Building2}
        title="Where they practice"
        count={`${currentPractices.length} of ${practices.length}`}
      >
        {practices.length ? (
          <ul className="space-y-2.5">
            {practices.map((practice) => (
              <AdvisorPracticeRow key={practice.id} practice={practice} readOnly />
            ))}
          </ul>
        ) : (
          <EmptyNote>No practice listed yet.</EmptyNote>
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
          <EmptyNote>No supporting documents attached yet.</EmptyNote>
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
                  application.advisor?.name,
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

      <Section icon={HeartHandshake} title="Working with young people">
        <div className="space-y-3">
          <DeclarationChip
            label="Safeguarding commitment"
            accepted={application.safeguarding_declaration_accepted}
            at={application.safeguarding_declaration_accepted_at}
          />
          {/* The commitments themselves, not just the fact one was ticked —
              "declaration signed" tells a reviewer nothing about what was
              signed, and this is the half a teacher is never asked for. */}
          <ol className="m-0 grid list-none gap-2 p-0">
            {SAFEGUARDING_COMMITMENTS.map((commitment, index) => (
              <li
                key={commitment}
                className="flex items-start gap-3 rounded-xl border border-cn-p-line bg-cn-p-page p-3"
              >
                <span
                  className={`grid h-5 w-5 flex-none place-items-center rounded-full text-[10px] font-bold ${
                    application.safeguarding_declaration_accepted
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

function DeclarationChip({ label, accepted, at }) {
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
      {accepted && at ? ` · ${formatDateTime(at)}` : accepted ? "" : " not signed"}
    </span>
  );
}
