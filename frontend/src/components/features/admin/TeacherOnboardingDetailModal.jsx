"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  BadgeCheck,
  Check,
  CheckCircle2,
  Eye,
  FileText,
  Gavel,
  Globe,
  Loader2,
  // eslint-disable-next-line no-unused-vars -- used by the commented chip
  // under EMAIL VERIFICATION DISABLED in `EvidenceStrip`.
  Mail,
  PenLine,
  X,
  XCircle,
} from "lucide-react";
import {
  getAdminTeacherApplication,
  reviewTeacherApplication,
} from "@/services/teacherOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { toastError, toastSuccess } from "@/lib/toast";
import { APPLICATION_STATUS } from "@/constants/teacherOnboarding";
import Loader from "@/components/ui/Loader";
import Modal from "@/components/ui/Modal";
import StatusBadge from "@/components/ui/StatusBadge";
import ApplicationSummary from "@/components/features/teachers/onboarding/ApplicationSummary";

/**
 * The four decisions an admin can record, and what each one actually does.
 *
 * DRAFT is absent because an unsubmitted application isn't theirs to touch,
 * and the server refuses it.
 *
 * Each option carries its **consequence** rather than only its name, because
 * these four are not equivalent and a list of verbs does not say so: one
 * sends an email with the admin's words in it, one hands somebody the ability
 * to publish courses to children and **cannot be undone here**, and one is a
 * refusal that can be reopened. `requiresNotes` mirrors
 * `TeacherOnboardingReviewSerializer.NOTES_REQUIRED_FOR`, and `confirm` is
 * set on the two that change what a person may do.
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
      "Opens their Faculty Portal, fills the empty parts of their public profile and emails them. Final — it cannot be undone here.",
    cta: "Approve application",
    tone: "primary",
    requiresNotes: false,
    notesHint: "Optional. Anything you write is included in their approval email.",
    confirm: {
      title: "Approve this application?",
      confirmLabel: "Approve",
      tone: "primary",
      message:
        "They will be able to create courses straight away. Approval is final here — to withdraw access later you suspend the account in Admin → Teachers.",
    },
  },
  {
    value: APPLICATION_STATUS.REJECTED,
    icon: XCircle,
    label: "Reject",
    consequence:
      "Tells them the application was not approved and emails them your notes. You can reopen it afterwards.",
    cta: "Reject application",
    tone: "danger",
    requiresNotes: true,
    notesHint: "Required. They read this word for word, so say what was missing.",
    confirm: {
      title: "Reject this application?",
      confirmLabel: "Reject",
      tone: "danger",
      message:
        "They are emailed your notes. Unlike approval this is not final — you can reopen the application later.",
    },
  },
];

const FIELD_CLASS =
  "w-full px-3 py-3 bg-cn-p-card border border-cn-p-line-2 focus:border-cn-p-accent focus:outline-none rounded-cn-p-sm text-sm text-cn-p-ink placeholder:text-cn-p-muted transition disabled:opacity-60";
const LABEL_CLASS =
  "block mb-1.5 text-[13px] font-semibold text-cn-p-ink";

/**
 * The four pieces of evidence an application is judged on, as one strip.
 *
 * It is here rather than left to the summary below because it is what a
 * reviewer triages on: an application missing one of the four is one they can
 * set aside without reading the prose, and an application carrying all four
 * is one where the job is checking that the four agree with each other —
 * which is the whole of what this review is. None of it is automatic.
 */
function EvidenceStrip({ application }) {
  const platforms = application.teaching_platforms || [];
  const items = [
    {
      icon: Globe,
      label: "Teaching now",
      detail: platforms.filter((entry) => entry.is_current).length
        ? `${platforms.filter((entry) => entry.is_current).length} place${
            platforms.filter((entry) => entry.is_current).length === 1 ? "" : "s"
          }`
        : "none listed",
      ok: platforms.some((entry) => entry.is_current),
    },
    {
      icon: FileText,
      label: "Degree or resume",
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
      label: "Declaration",
      detail: application.identity_declaration_accepted ? "signed" : "not signed",
      ok: Boolean(application.identity_declaration_accepted),
    },
    // --- EMAIL VERIFICATION DISABLED (Dec 2026) ------------------------
    // Off with the check behind it. Left on, every application in the queue
    // would show a red cross against evidence nothing asks for any more,
    // which reads to a reviewer as an incomplete application. One switch:
    //     grep -rn "EMAIL VERIFICATION DISABLED" backend frontend/src
    //
    // Not evidence about the applicant's teaching, and here anyway: it is the
    // address every message about this application is sent to, including the
    // decision recorded below. An application cannot be submitted without it
    // (`missing_requirements`), so on a queued application this is always
    // ticked — it is on the strip so a reviewer can see *which* address, and
    // that somebody opened a link in it.
    //
    // {
    //   icon: Mail,
    //   label: "Email confirmed",
    //   detail: application.teacher?.email || "no address",
    //   ok: Boolean(application.email_verified),
    // },
    // -------------------------------------------------------------------
  ];

  return (
    <div className="grid gap-2 sm:grid-cols-2">
      {items.map((item) => (
        <div
          key={item.label}
          className={`flex items-center gap-2.5 rounded-xl border px-3 py-2.5 ${
            item.ok
              ? "bg-cn-p-ok-bg border-cn-p-accent-soft"
              : "bg-cn-p-page border-cn-p-line"
          }`}
        >
          <item.icon
            className={`w-4 h-4 shrink-0 ${item.ok ? "text-cn-p-accent" : "text-cn-p-ink-2"}`}
          />
          <span className="min-w-0 flex-1">
            <span className="block text-[13px] font-semibold text-cn-p-ink truncate">
              {item.label}
            </span>
            <span className="block text-[11px] text-cn-p-ink-2 truncate">{item.detail}</span>
          </span>
          {item.ok ? (
            <Check className="w-3.5 h-3.5 shrink-0 text-cn-p-accent" />
          ) : (
            <X className="w-3.5 h-3.5 shrink-0 text-cn-p-ink-2" />
          )}
        </div>
      ))}
    </div>
  );
}

function InfoRow({ label, value }) {
  if (!value) return null;
  return (
    <div className="flex items-center justify-between gap-4 text-sm py-1.5">
      <span className="text-cn-p-ink-2 font-light shrink-0">{label}</span>
      <span className="text-cn-p-ink font-medium text-right truncate">{value}</span>
    </div>
  );
}

/**
 * One teacher application, in full, with the decision controls under it.
 *
 * The row in the queue table is a flattened summary and carries no documents,
 * so the modal fetches the detail itself rather than rendering a half-row —
 * and renders it through the same `ApplicationSummary` the applicant saw, so
 * a reviewer is judging what was actually sent.
 */
export default function TeacherOnboardingDetailModal({ isOpen, onClose, applicationId }) {
  const queryClient = useQueryClient();
  // Nothing is pre-selected: the four decisions are not interchangeable, and
  // a dropdown that opens on one of them is a decision somebody can record by
  // pressing the primary button without having made it.
  const [decision, setDecision] = useState(null);
  const [notes, setNotes] = useState("");
  const [fieldError, setFieldError] = useState("");
  const [isConfirmOpen, setIsConfirmOpen] = useState(false);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["teacher-onboarding", "admin", applicationId],
    queryFn: async () => (await getAdminTeacherApplication(applicationId))?.data,
    enabled: isOpen && Boolean(applicationId),
  });

  const reviewMutation = useMutation({
    mutationFn: (payload) => reviewTeacherApplication(applicationId, payload),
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
  const selected = DECISIONS.find((option) => option.value === decision) || null;
  const requiresNotes = Boolean(selected?.requiresNotes);
  // While the confirmation is up the choice and the note are held still, so
  // what is confirmed is what was read.
  const isLocked = isSubmitting || isConfirmOpen;

  const handleClose = () => {
    if (isSubmitting) return;
    onClose();
  };

  /**
   * The primary button. A decision that changes what somebody may do asks
   * once before it is sent; the other two are recorded straight away, because
   * a confirmation on every click is a confirmation nobody reads.
   */
  const handlePrimary = () => {
    if (!selected) return;
    if (requiresNotes && !notes.trim()) {
      setFieldError("Explain your decision — the teacher reads this note.");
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
      setFieldError("Explain your decision — the teacher reads this note.");
      return;
    }

    try {
      const response = await reviewMutation.mutateAsync({
        status: decision,
        reviewNotes: trimmedNotes,
      });
      // Prefix match: this one call refreshes the queue pages, the summary
      // counts and this application's own detail query.
      await queryClient.invalidateQueries({ queryKey: ["teacher-onboarding", "admin"] });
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
      title={data?.teacher?.name || "Teacher application"}
      subtitle={data?.teacher?.email || "Review this application"}
      // Wider than the usual admin dialog because the documents open inside
      // it: a scanned certificate or a PDF page is unreadable at 48rem.
      maxWidth="max-w-4xl"
    >
      {isLoading && <Loader tone="cobalt" label="Loading application..." />}

      {isError && (
        <p className="text-sm text-cn-p-ink-2 font-light py-6 text-center">
          {getApiErrorMessage(error, "Unable to load this application.")}
        </p>
      )}

      {data && (
        <div className="space-y-5">
          <div className="flex items-center justify-between gap-3">
            <span className="text-xs text-cn-p-ink-2 font-semibold">
              What this application produced
            </span>
            <StatusBadge tone="cobalt" size="lg" status={data.status} />
          </div>

          <EvidenceStrip application={data} />

          <div className="border-t border-cn-p-line pt-3">
            <InfoRow label="Submitted" value={formatDateTime(data.submitted_at)} />
            <InfoRow label="Last updated" value={formatDateTime(data.updated_at)} />
            <InfoRow label="Reviewed by" value={data.reviewed_by?.name} />
            <InfoRow label="Reviewed" value={formatDateTime(data.reviewed_at)} />
          </div>

          {data.review_notes && (
            <div className="p-4 rounded-xl bg-cn-p-page border border-cn-p-line">
              <p className="text-[10px] font-sans text-cn-p-ink-2 font-medium mb-1.5">
                Previous review notes
              </p>
              <p className="text-sm text-cn-p-ink font-light leading-relaxed whitespace-pre-wrap">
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
            <ApplicationSummary application={data} />
          </div>

          {isApproved ? (
            <div className="flex items-center gap-2 text-sm text-cn-p-ok bg-cn-p-ok-bg border border-cn-p-ok-bg rounded-xl p-4">
              <Check className="w-4 h-4 shrink-0" />
              This teacher has been approved. To withdraw their access, suspend the account from
              Admin → Teachers.
            </div>
          ) : isDraft ? (
            <div className="text-sm text-cn-p-ink-2 font-light bg-cn-p-page border border-cn-p-line rounded-xl p-4">
              This application hasn't been submitted yet, so there's nothing to decide on. It
              will appear in the queue as soon as the teacher sends it.
            </div>
          ) : (
            <div className="border-t border-cn-p-line pt-5 space-y-4">
              <div>
                <span className={LABEL_CLASS}>Decision</span>
                <div className="grid gap-2 sm:grid-cols-2">
                  {DECISIONS.map((option) => {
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
                          name="onboarding-decision"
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
                          <span className="mt-0.5 block text-[11px] font-light leading-relaxed text-cn-p-ink-2">
                            {option.consequence}
                          </span>
                        </span>
                      </label>
                    );
                  })}
                </div>
              </div>

              <div>
                <label htmlFor="onboarding-review-notes" className={LABEL_CLASS}>
                  Notes to the teacher {requiresNotes && <span className="text-cn-p-bad">*</span>}
                </label>
                <textarea
                  id="onboarding-review-notes"
                  value={notes}
                  onChange={(event) => {
                    setNotes(event.target.value);
                    setFieldError("");
                  }}
                  disabled={isLocked}
                  rows={4}
                  maxLength={4000}
                  placeholder="The teacher reads this word for word, and it is emailed to them."
                  className={`${FIELD_CLASS} resize-none`}
                />
                {fieldError ? (
                  <p className="text-[11px] text-cn-p-bad mt-1">{fieldError}</p>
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
                  against the parent's own scrolling box — measured at 968px
                  above the viewport on a long application. Asking here also
                  puts the question where the admin is already looking. */}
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
                      <p className="mt-1 text-xs font-light leading-relaxed text-cn-p-ink-2">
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
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          Saving...
                        </>
                      ) : (
                        selected.confirm.confirmLabel
                      )}
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-3 pt-1">
                  <button
                    type="button"
                    onClick={handleClose}
                    disabled={isSubmitting}
                    className="px-4 py-3 bg-transparent hover:bg-cn-p-page text-cn-p-ink text-sm font-semibold rounded-cn-p-sm transition-colors duration-150 border border-cn-p-line disabled:opacity-60 disabled:cursor-not-allowed"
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
                        <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <Gavel className="w-3.5 h-3.5" />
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
