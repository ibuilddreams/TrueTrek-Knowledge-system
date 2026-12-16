"use client";

import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  BadgeCheck,
  Building2,
  Check,
  CheckCircle2,
  Eye,
  FileText,
  Gavel,
  HeartHandshake,
  Loader2,
  PenLine,
  X,
  XCircle,
} from "lucide-react";
import {
  getAdminAdvisorApplication,
  reviewAdvisorApplication,
} from "@/services/advisorOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { toastError, toastSuccess } from "@/lib/toast";
import { APPLICATION_ORIGIN, APPLICATION_STATUS } from "@/constants/advisorOnboarding";
import Loader from "@/components/ui/Loader";
import Modal from "@/components/ui/Modal";
import StatusBadge from "@/components/ui/StatusBadge";
import AdvisorApplicationSummary from "@/components/features/teachers/advisor-onboarding/AdvisorApplicationSummary";

/**
 * Three of the four decisions an admin can record, and what each one actually
 * does. The fourth, rejecting, is in `REJECT_DECISIONS` below because it is
 * the one whose consequence depends on the applicant's origin;
 * `decisionsFor` puts the right one on the end of this list.
 *
 * DRAFT is absent because an unsubmitted application isn't theirs to touch,
 * and the server refuses it.
 *
 * Each option carries its **consequence** rather than only its name, because
 * these four are not equivalent and a list of verbs does not say so. The
 * stakes here are higher than on a teacher application and the copy says so:
 * approving puts somebody on the public advisory roster and lets them take
 * one-to-one video meetings with students who may be minors, and it
 * **cannot be undone here**. `requiresNotes` mirrors
 * `AdvisorOnboardingReviewSerializer.NOTES_REQUIRED_FOR`, and `confirm` is set
 * on the two that change what a person may do.
 *
 * The notes hints are written against what the server really does with the
 * field: `review_onboarding` stores `review_notes` on the row whichever
 * decision is recorded, and the applicant's own screen prints it — so a note
 * left on "under review" is not private, and saying otherwise would be the
 * one mistake this panel could make.
 */
const DECISIONS = [
  {
    value: APPLICATION_STATUS.UNDER_REVIEW,
    icon: Eye,
    label: "Mark as under review",
    consequence:
      "Shows the rest of the team you have picked this up, and tells the applicant "
      + "somebody is reading it. No decision is recorded.",
    cta: "Mark as under review",
    tone: "neutral",
    requiresNotes: false,
    notesHint:
      "Optional. Anything you write here shows on their application and is "
      + "included in the email telling them it has been picked up.",
    confirm: null,
  },
  {
    value: APPLICATION_STATUS.CHANGES_REQUESTED,
    icon: PenLine,
    label: "Request changes",
    consequence: "Reopens the application for editing and emails them your notes.",
    cta: "Send back for changes",
    tone: "neutral",
    requiresNotes: true,
    notesHint:
      "Required. This is the whole of what they are told to fix, so name the step and the problem.",
    confirm: null,
  },
  {
    value: APPLICATION_STATUS.APPROVED,
    icon: CheckCircle2,
    label: "Approve",
    consequence:
      "Puts them on the advisory roster, opens their portal, fills the empty parts of their public profile and emails them. Final — it cannot be undone here.",
    cta: "Approve application",
    tone: "primary",
    requiresNotes: false,
    notesHint: "Optional. Anything you write is included in their approval email.",
    confirm: {
      title: "Put this person on the advisory council?",
      confirmLabel: "Approve",
      tone: "primary",
      message:
        "Students will be able to find them on the advisor roster, send them questions and book one-to-one video meetings — including students who are under eighteen. Check the video, the documents and the places they practice agree with each other, and that they have accepted the safeguarding commitment. Approval is final here: to withdraw it later you clear their advisor flag in Admin → Teachers, or suspend the account.",
    },
  },
];

/**
 * Rejecting, which is the one decision whose consequence depends on who is
 * being refused — and the only place in this panel the origin changes
 * anything rather than merely being shown.
 *
 * A `SIGNUP` account exists for no reason but this application, so
 * `advisor_onboarding.services.removes_account_on_rejection` deletes it with
 * the refusal; that makes rejection as final as approval and in the opposite
 * direction, which the copy and the button both have to say. An
 * `EXISTING_TEACHER` upgrade is the exact opposite: that teacher was vetted,
 * may be running courses and live classes today, and asked only for an extra
 * capability — a refusal leaves them precisely where they started, their
 * portal untouched and the application reopenable.
 *
 * Getting this the wrong way round is the worst mistake this file could make,
 * so the copy is keyed on the application's own origin rather than written
 * once and softened. The fallback is SIGNUP because that is the model's own
 * default for the column, and because the panel only renders once the
 * application has loaded, so it is never what a reviewer actually reads.
 */
const REJECT_DECISIONS = {
  [APPLICATION_ORIGIN.SIGNUP]: {
    value: APPLICATION_STATUS.REJECTED,
    icon: XCircle,
    label: "Reject",
    consequence:
      "Emails them your notes, then deletes the account and everything on this "
      + "application. Final — there is nothing left to reopen.",
    cta: "Reject and delete the account",
    tone: "danger",
    requiresNotes: true,
    notesHint: "Required. They read this word for word, so say what was missing.",
    confirm: {
      title: "Reject this and delete the account?",
      confirmLabel: "Reject and delete",
      tone: "danger",
      message:
        "This account was created to apply to the council, so it is deleted along with the application, the places they practice, the documents and the video. There is nothing left to reopen, so if this is something they could put right, send it back for changes instead. They are emailed your notes, and they can apply again with the same email address.",
    },
  },
  [APPLICATION_ORIGIN.EXISTING_TEACHER]: {
    value: APPLICATION_STATUS.REJECTED,
    icon: XCircle,
    label: "Reject",
    consequence:
      "Tells them the application was not approved and emails them your notes. "
      + "Their teaching account is untouched, and you can reopen this afterwards.",
    cta: "Reject application",
    tone: "danger",
    requiresNotes: true,
    notesHint:
      "Required. They read this word for word, and they go on teaching here, so "
      + "say what was missing.",
    confirm: {
      title: "Reject this application?",
      confirmLabel: "Reject",
      tone: "danger",
      message:
        "They keep their teaching account, their courses and their portal exactly as they are — only the advisor capability is refused. They are emailed your notes, and unlike approval this is not final: you can reopen the application later.",
    },
  },
};

/** The four options for one application, with the right rejection in place. */
function decisionsFor(origin) {
  return [
    ...DECISIONS,
    REJECT_DECISIONS[origin] || REJECT_DECISIONS[APPLICATION_ORIGIN.SIGNUP],
  ];
}

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";
const LABEL_CLASS = "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";

/**
 * The evidence an application is judged on, as one strip.
 *
 * It is here rather than left to the summary below because it is what a
 * reviewer triages on: an application missing one of these is one they can set
 * aside without reading the prose, and an application carrying all of them is
 * one where the job is checking that they agree with each other — which is the
 * whole of what this review is. None of it is automatic.
 *
 * **Safeguarding is on the strip and is the entry this has that the teacher
 * application's does not.** An advisor meets a young person alone on video; an
 * application that has not accepted those terms must never be approved by
 * somebody who did not notice.
 */
function EvidenceStrip({ application }) {
  const practices = application.practices || [];
  const currentCount = practices.filter((entry) => entry.is_current).length;
  const items = [
    {
      icon: Building2,
      label: "Practising now",
      detail: currentCount
        ? `${currentCount} place${currentCount === 1 ? "" : "s"}`
        : "none listed",
      ok: currentCount > 0,
    },
    {
      icon: FileText,
      label: "Supporting document",
      detail: `${application.credentials?.length || 0} document${
        (application.credentials?.length || 0) === 1 ? "" : "s"
      }`,
      ok: Boolean(application.has_qualifying_document),
    },
    {
      icon: BadgeCheck,
      label: "Identity video",
      detail: application.verification_code || "no code",
      ok: Boolean(application.verification_video_url),
    },
    {
      icon: Check,
      label: "Identity declaration",
      detail: application.identity_declaration_accepted ? "signed" : "not signed",
      ok: Boolean(application.identity_declaration_accepted),
    },
    {
      icon: HeartHandshake,
      label: "Safeguarding commitment",
      detail: application.safeguarding_declaration_accepted ? "accepted" : "not accepted",
      ok: Boolean(application.safeguarding_declaration_accepted),
    },
  ];

  return (
    <div className="grid gap-2 sm:grid-cols-2">
      {items.map((item) => (
        <div
          key={item.label}
          className={`flex items-center gap-2.5 rounded-xl border px-3 py-2.5 ${
            item.ok
              ? "border-cn-p-accent-soft bg-cn-p-ok-bg"
              : "border-cn-p-line bg-cn-p-page"
          }`}
        >
          <item.icon
            className={`h-4 w-4 shrink-0 ${item.ok ? "text-cn-p-accent" : "text-cn-p-ink-2"}`}
          />
          <span className="min-w-0 flex-1">
            <span className="block truncate text-[13px] font-semibold text-cn-p-ink">
              {item.label}
            </span>
            <span className="block truncate text-[11px] text-cn-p-ink-2">{item.detail}</span>
          </span>
          {item.ok ? (
            <Check className="h-3.5 w-3.5 shrink-0 text-cn-p-accent" />
          ) : (
            <X className="h-3.5 w-3.5 shrink-0 text-cn-p-ink-2" />
          )}
        </div>
      ))}
    </div>
  );
}

function InfoRow({ label, value }) {
  if (!value) return null;
  return (
    <div className="flex items-center justify-between gap-4 py-1.5 text-sm">
      <span className="shrink-0 font-light text-cn-p-ink-2">{label}</span>
      <span className="truncate text-right font-medium text-cn-p-ink">{value}</span>
    </div>
  );
}

/**
 * One advisor application, in full, with the decision controls under it.
 *
 * The row in the queue is a flattened summary and carries no documents, so the
 * modal fetches the detail itself rather than rendering a half-row — and
 * renders it through the same `AdvisorApplicationSummary` the applicant saw,
 * so a reviewer is judging what was actually sent.
 */
export default function AdvisorOnboardingDetailModal({ isOpen, onClose, applicationId }) {
  const queryClient = useQueryClient();
  // Nothing is pre-selected: the four decisions are not interchangeable, and a
  // dropdown that opens on one of them is a decision somebody can record by
  // pressing the primary button without having made it.
  const [decision, setDecision] = useState(null);
  const [notes, setNotes] = useState("");
  const [fieldError, setFieldError] = useState("");
  const [isConfirmOpen, setIsConfirmOpen] = useState(false);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["advisor-onboarding", "admin", applicationId],
    queryFn: async () => (await getAdminAdvisorApplication(applicationId))?.data,
    enabled: isOpen && Boolean(applicationId),
  });

  const reviewMutation = useMutation({
    mutationFn: (payload) => reviewAdvisorApplication(applicationId, payload),
  });

  useEffect(() => {
    if (!isOpen) return;
    setDecision(null);
    setNotes("");
    setFieldError("");
    setIsConfirmOpen(false);
  }, [isOpen, applicationId]);

  const isSubmitting = reviewMutation.isPending;
  const isApproved = data?.status === APPLICATION_STATUS.APPROVED;
  const isDraft = data?.status === APPLICATION_STATUS.DRAFT;
  // Rebuilt per application rather than module-level, because the rejection's
  // copy and button depend on the origin — see REJECT_DECISIONS.
  const decisions = useMemo(() => decisionsFor(data?.origin), [data?.origin]);
  const selected = decisions.find((option) => option.value === decision) || null;
  const requiresNotes = Boolean(selected?.requiresNotes);
  // While the confirmation is up the choice and the note are held still, so
  // what is confirmed is what was read.
  const isLocked = isSubmitting || isConfirmOpen;

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  /**
   * The primary button. A decision that changes what somebody may do asks once
   * before it is sent; the other two are recorded straight away, because a
   * confirmation on every click is a confirmation nobody reads.
   */
  const handlePrimary = () => {
    if (!selected) return;
    if (requiresNotes && !notes.trim()) {
      setFieldError("Explain your decision — the applicant reads this note.");
      return;
    }
    if (selected.confirm) {
      setIsConfirmOpen(true);
      return;
    }
    commitDecision();
  };

  const commitDecision = async () => {
    const trimmedNotes = notes.trim();
    if (!selected) return;
    if (requiresNotes && !trimmedNotes) {
      setFieldError("Explain your decision — the applicant reads this note.");
      return;
    }

    try {
      const response = await reviewMutation.mutateAsync({
        status: decision,
        reviewNotes: trimmedNotes,
      });
      // Prefix match: this one call refreshes the queue pages, the summary
      // counts and this application's own detail query.
      await queryClient.invalidateQueries({ queryKey: ["advisor-onboarding", "admin"] });
      toastSuccess(response?.message || "Application updated successfully.");
      setIsConfirmOpen(false);
      handleClose();
    } catch (requestError) {
      // The confirm step closes on a failure so the message underneath it is
      // readable — the decision is still selected and can be sent again.
      setIsConfirmOpen(false);
      const message = getApiErrorMessage(requestError, "Unable to update this application.");
      setFieldError(message);
      toastError(message);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={handleClose}
      icon={Gavel}
      title={data?.advisor?.name || "Advisor application"}
      subtitle={
        data?.advisory_category
          ? `${data.advisory_category} · ${data?.advisor?.email || ""}`
          : data?.advisor?.email || "Review this application"
      }
      // Wider than the usual admin dialog because the documents open inside
      // it: a scanned licence or a PDF page is unreadable at 48rem.
      maxWidth="max-w-4xl"
    >
      {isLoading && <Loader tone="cobalt" label="Loading application..." />}

      {isError && (
        <p className="py-6 text-center text-sm font-light text-cn-p-ink-2">
          {getApiErrorMessage(error, "Unable to load this application.")}
        </p>
      )}

      {data && (
        <div className="space-y-5">
          <div className="flex items-center justify-between gap-3">
            <span className="text-xs font-semibold text-cn-p-ink-2">
              What this application produced
            </span>
            <StatusBadge tone="cobalt" size="lg" status={data.status} />
          </div>

          <EvidenceStrip application={data} />

          <div className="border-t border-cn-p-line pt-3">
            {/* Who they already are here, before what they are asking for.
                "Already teaching here" means there is a history on this
                platform a reviewer can look at — and nothing more: approval
                to teach a course is not approval to sit alone on video with
                one young person, which is what the six requirements below
                are for. */}
            <InfoRow label="Applicant" value={data.origin_display} />
            <InfoRow label="Applying for" value={data.advisory_category} />
            <InfoRow label="Time they can give" value={data.availability_display} />
            <InfoRow label="Submitted" value={formatDateTime(data.submitted_at)} />
            <InfoRow label="Last updated" value={formatDateTime(data.updated_at)} />
            <InfoRow label="Reviewed by" value={data.reviewed_by?.name} />
            <InfoRow label="Reviewed" value={formatDateTime(data.reviewed_at)} />
          </div>

          {data.review_notes && (
            <div className="rounded-xl border border-cn-p-line bg-cn-p-page p-4">
              <p className="mb-1.5 font-sans text-[10px] font-medium text-cn-p-ink-2">
                Previous review notes
              </p>
              <p className="text-sm leading-relaxed font-light whitespace-pre-wrap text-cn-p-ink">
                {data.review_notes}
              </p>
            </div>
          )}

          {/* Every document opens **inside** its own row here — see
              `CredentialRow`. A reviewer reads the evidence against the rest
              of the application, and a new tab puts the two in different
              windows while a nested dialog would render off screen for the
              reason the confirmation below is asked in place. */}
          <div className="border-t border-cn-p-line pt-5">
            <AdvisorApplicationSummary application={data} />
          </div>

          {isApproved ? (
            <div className="flex items-center gap-2 rounded-xl border border-cn-p-ok-bg bg-cn-p-ok-bg p-4 text-sm text-cn-p-ok">
              <Check className="h-4 w-4 shrink-0" />
              This advisor has been approved and is on the roster. To withdraw their
              access, clear their advisor flag or suspend the account from Admin →
              Teachers.
            </div>
          ) : isDraft ? (
            <div className="rounded-xl border border-cn-p-line bg-cn-p-page p-4 text-sm font-light text-cn-p-ink-2">
              This application hasn&apos;t been submitted yet, so there&apos;s nothing to
              decide on. It will appear in the queue as soon as the applicant sends it.
            </div>
          ) : (
            <div className="space-y-4 border-t border-cn-p-line pt-5">
              <div>
                <span className={LABEL_CLASS}>Decision</span>
                <div className="grid gap-2 sm:grid-cols-2">
                  {decisions.map((option) => {
                    const isActive = option.value === decision;
                    return (
                      <label
                        key={option.value}
                        className={`relative flex cursor-pointer items-start gap-3 rounded-cn-p-sm border p-3 transition ${
                          isActive
                            ? option.tone === "danger"
                              ? "border-cn-p-bad bg-cn-p-bad-bg"
                              : "border-cn-p-accent bg-cn-p-soft"
                            : "border-cn-p-line-2 bg-cn-p-card hover:border-cn-p-accent-soft"
                        } ${isLocked ? "pointer-events-none opacity-60" : ""}`}
                      >
                        <input
                          type="radio"
                          name="advisor-onboarding-decision"
                          value={option.value}
                          checked={isActive}
                          onChange={() => {
                            setDecision(option.value);
                            setFieldError("");
                          }}
                          disabled={isLocked}
                          className="sr-only"
                        />
                        <option.icon
                          className={`mt-0.5 h-4 w-4 shrink-0 ${
                            isActive
                              ? option.tone === "danger"
                                ? "text-cn-p-bad"
                                : "text-cn-p-accent"
                              : "text-cn-p-ink-2"
                          }`}
                        />
                        <span className="min-w-0">
                          <span className="block text-[13px] font-semibold text-cn-p-ink">
                            {option.label}
                          </span>
                          <span className="mt-0.5 block text-[11px] leading-relaxed font-light text-cn-p-ink-2">
                            {option.consequence}
                          </span>
                        </span>
                      </label>
                    );
                  })}
                </div>
              </div>

              <div>
                <label htmlFor="advisor-onboarding-review-notes" className={LABEL_CLASS}>
                  Notes to the applicant{" "}
                  {requiresNotes && <span className="text-cn-p-bad">*</span>}
                </label>
                <textarea
                  id="advisor-onboarding-review-notes"
                  value={notes}
                  onChange={(event) => {
                    setNotes(event.target.value);
                    setFieldError("");
                  }}
                  disabled={isLocked}
                  rows={4}
                  maxLength={4000}
                  placeholder="The applicant reads this word for word, and it is emailed to them."
                  className={`${FIELD_CLASS} resize-none`}
                />
                {fieldError ? (
                  <p className="mt-1 text-[11px] text-cn-p-bad">{fieldError}</p>
                ) : (
                  <p className="mt-1 text-[11px] text-cn-p-ink-2">
                    {selected
                      ? selected.notesHint
                      : "Choose a decision above to see whether a note is required."}
                  </p>
                )}
              </div>

              {/* The confirmation is asked **in place** rather than in a
                  nested dialog. `ui/ConfirmDialog` is itself a Modal, and a
                  Modal inside this one lands off screen: the parent's
                  backdrop-filter makes it the containing block for its
                  `position: fixed` children, so a nested overlay resolves
                  against the parent's own scrolling box. Asking here also puts
                  the question where the admin is already looking. */}
              {isConfirmOpen && selected?.confirm ? (
                <div
                  role="alertdialog"
                  aria-label={selected.confirm.title}
                  className={`rounded-cn-p-sm border p-4 ${
                    selected.confirm.tone === "danger"
                      ? "border-cn-p-bad bg-cn-p-bad-bg"
                      : "border-cn-p-accent-soft bg-cn-p-soft"
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <AlertTriangle
                      className={`mt-0.5 h-4 w-4 shrink-0 ${
                        selected.confirm.tone === "danger"
                          ? "text-cn-p-bad"
                          : "text-cn-p-accent"
                      }`}
                    />
                    <div className="min-w-0">
                      <p className="text-[13px] font-semibold text-cn-p-ink">
                        {selected.confirm.title}
                      </p>
                      <p className="mt-1 text-xs leading-relaxed font-light text-cn-p-ink-2">
                        {selected.confirm.message}
                      </p>
                    </div>
                  </div>

                  <div className="mt-4 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
                    <button
                      type="button"
                      onClick={() => setIsConfirmOpen(false)}
                      disabled={isSubmitting}
                      className="rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-4 py-3 text-sm font-semibold text-cn-p-ink transition-colors duration-150 hover:border-cn-p-ink disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      Back
                    </button>
                    <button
                      type="button"
                      onClick={commitDecision}
                      disabled={isSubmitting}
                      className={`flex items-center justify-center gap-2 rounded-cn-p-sm px-6 py-3 text-sm font-semibold text-white transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-60 ${
                        selected.confirm.tone === "danger"
                          ? "bg-cn-p-bad hover:bg-cn-p-bad/90"
                          : "bg-cn-p-accent hover:bg-cn-p-accent-hover"
                      }`}
                    >
                      {isSubmitting ? (
                        <>
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          Saving...
                        </>
                      ) : (
                        selected.confirm.confirmLabel
                      )}
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col-reverse gap-3 pt-1 sm:flex-row sm:justify-end">
                  <button
                    type="button"
                    onClick={handleClose}
                    disabled={isSubmitting}
                    className="rounded-cn-p-sm border border-cn-p-line bg-transparent px-4 py-3 text-sm font-semibold text-cn-p-ink transition-colors duration-150 hover:bg-cn-p-page disabled:cursor-not-allowed disabled:opacity-60"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={handlePrimary}
                    disabled={isSubmitting || !selected}
                    title={selected ? selected.cta : "Choose a decision first"}
                    className={`flex items-center justify-center gap-2 rounded-cn-p-sm px-6 py-3 text-sm font-semibold text-white transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-60 ${
                      selected?.tone === "danger"
                        ? "bg-cn-p-bad hover:bg-cn-p-bad/90"
                        : "bg-cn-p-accent hover:bg-cn-p-accent-hover"
                    }`}
                  >
                    {isSubmitting ? (
                      <>
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <Gavel className="h-3.5 w-3.5" />
                        {selected ? selected.cta : "Record decision"}
                      </>
                    )}
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </Modal>
  );
}
