"use client";

import { BadgeCheck, Check, ExternalLink, FileText, Film, Globe, X } from "lucide-react";
import {
  QUALIFICATION_OPTIONS,
  verificationScript,
} from "@/constants/teacherOnboarding";
import { formatDateTime } from "@/lib/adminFormatters";
import CredentialRow from "./CredentialRow";
import TeachingPlatformRow from "./TeachingPlatformRow";

function SummaryBlock({ label, children }) {
  return (
    <div className="min-w-0 py-3 border-b border-cn-p-line last:border-b-0 last:pb-0">
      <p className="text-[10px] font-sans text-cn-p-ink-2 font-medium mb-1">
        {label}
      </p>
      <div className="min-w-0 text-sm text-cn-p-ink font-light leading-relaxed break-words [overflow-wrap:anywhere] whitespace-pre-wrap">
        {children}
      </div>
    </div>
  );
}

function qualificationLabel(value) {
  return QUALIFICATION_OPTIONS.find((option) => option.value === value)?.label || "—";
}

/**
  * Everything an application says, rendered once.
   *
   * Three screens show this: the teacher's review step before they submit, the
   * read-only panel they see while it is with the review team, and the admin's
   * review modal. They are deliberately the same component — a reviewer
   * approving something laid out differently from what the applicant sent is
   * how a detail goes missing.
   *
   * `withDocuments` swaps the plain document list for the full rows with their
   * open links, which is what the reviewer needs and the applicant has already
   * seen on the credentials step.
   *
   * The identity block prints the **code beside the video** rather than the
   * video alone, because the code is what makes the video evidence: the
   * reviewer's job is to hear this application's own code said by the face on
   * screen, which a clip recorded for anything else cannot contain.
   */
export default function ApplicationSummary({ application, withDocuments = false }) {
  const platforms = application.teaching_platforms || [];
  const currentPlatforms = platforms.filter((platform) => platform.is_current);
  // Keyed by what each link *is*, never by the URL: an applicant who pastes
  // the same address into two of the three fields is ordinary, and React
  // refuses two children sharing a key by dropping one of them.
  const links = [
    { label: "LinkedIn", url: application.linkedin_url },
    { label: "Website", url: application.portfolio_url },
    { label: "Teaching video", url: application.public_video_url },
  ].filter((link) => Boolean(link.url));

  return (
    <div>
      <SummaryBlock label="Headline">{application.headline || "—"}</SummaryBlock>
      <SummaryBlock label="About">{application.bio || "—"}</SummaryBlock>
      <SummaryBlock label="Highest qualification">
        {qualificationLabel(application.highest_qualification)}
      </SummaryBlock>
      <SummaryBlock label="Years of experience">
        {application.years_of_experience ?? "—"}
      </SummaryBlock>
      <SummaryBlock label="Subjects">
        {application.expertise?.length ? (
          <div className="flex flex-wrap gap-2">
            {application.expertise.map((subject) => (
              <span
                key={subject}
                className="inline-flex items-center rounded-full bg-cn-p-page border border-cn-p-line px-3 py-1 text-xs font-sans text-cn-p-ink"
              >
                {subject}
              </span>
            ))}
          </div>
        ) : (
          "—"
        )}
      </SummaryBlock>
      <SummaryBlock label="Teaching approach">
        {application.teaching_statement || "—"}
      </SummaryBlock>

      {links.length > 0 && (
        <SummaryBlock label="Links">
          <div className="flex flex-col gap-1.5">
            {links.map(({ label, url }) => (
              <a
                key={label}
                href={url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-cn-p-accent hover:text-cn-p-accent-hover transition truncate"
              >
                <ExternalLink className="w-3.5 h-3.5 shrink-0" />
                <span className="truncate">
                  <span className="text-cn-p-ink-2">{label}: </span>
                  {url}
                </span>
              </a>
            ))}
          </div>
        </SummaryBlock>
      )}

      <SummaryBlock
        label={`Teaching now (${currentPlatforms.length} of ${platforms.length})`}
      >
        {platforms.length ? (
          withDocuments ? (
            <ul className="space-y-2.5">
              {platforms.map((platform) => (
                <TeachingPlatformRow key={platform.id} platform={platform} readOnly />
              ))}
            </ul>
          ) : (
            <ul className="space-y-1.5">
              {platforms.map((platform) => (
                <li key={platform.id} className="flex items-center gap-2">
                  <Globe className="w-3.5 h-3.5 text-cn-p-ink-2 shrink-0" />
                  <span className="truncate">
                    {platform.display_name}
                    <span className="text-cn-p-ink-2">
                      {" · "}
                      {platform.is_current ? "teaching now" : "previously"}
                    </span>
                  </span>
                </li>
              ))}
            </ul>
          )
        ) : (
          "—"
        )}
      </SummaryBlock>

      <SummaryBlock label={`Documents (${application.credentials?.length || 0})`}>
        {application.credentials?.length ? (
          withDocuments ? (
            <ul className="space-y-2.5">
              {application.credentials.map((credential) => (
                <CredentialRow key={credential.id} credential={credential} readOnly />
              ))}
            </ul>
          ) : (
            <ul className="space-y-1.5">
              {application.credentials.map((credential) => (
                <li key={credential.id} className="flex items-center gap-2">
                  <FileText className="w-3.5 h-3.5 text-cn-p-ink-2 shrink-0" />
                  <span className="truncate">
                    {credential.title}
                    <span className="text-cn-p-ink-2"> · {credential.credential_type_display}</span>
                  </span>
                </li>
              ))}
            </ul>
          )
        ) : (
          "—"
        )}
      </SummaryBlock>

      <SummaryBlock label="Identity check">
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-cn-p-page border border-cn-p-line px-3 py-1 text-xs font-sans text-cn-p-ink">
              <BadgeCheck className="w-3.5 h-3.5 text-cn-p-accent" />
              Code: <strong className="font-semibold tracking-wider">
                {application.verification_code || "—"}
              </strong>
            </span>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-sans ${
                application.identity_declaration_accepted
                  ? "bg-cn-p-ok-bg border-cn-p-accent-soft text-cn-p-accent"
                  : "bg-cn-p-page border-cn-p-line text-cn-p-ink-2"
              }`}
            >
              {application.identity_declaration_accepted ? (
                <Check className="w-3.5 h-3.5" />
              ) : (
                <X className="w-3.5 h-3.5" />
              )}
              Declaration
              {application.identity_declaration_accepted_at
                ? ` · ${formatDateTime(application.identity_declaration_accepted_at)}`
                : " not signed"}
            </span>
          </div>

          {application.verification_video_url ? (
            <div className="space-y-2">
              <video
                src={application.verification_video_url}
                controls
                preload="metadata"
                className="w-full max-h-64 rounded-xl bg-cn-p-ink"
              />
              <p className="text-[11px] text-cn-p-ink-2">
                Listen for: “{verificationScript(
                  application.teacher?.name,
                  application.verification_code,
                )}”
              </p>
              <a
                href={application.verification_video_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-cn-p-accent hover:text-cn-p-accent-hover transition"
              >
                <Film className="w-3.5 h-3.5" />
                {application.verification_video_name || "Open video"}
                <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          ) : (
            <p className="text-sm text-cn-p-ink-2">No verification video yet.</p>
          )}
        </div>
      </SummaryBlock>
    </div>
  );
}
