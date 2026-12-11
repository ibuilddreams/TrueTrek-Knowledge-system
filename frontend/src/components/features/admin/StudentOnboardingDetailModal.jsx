"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  BadgeCheck,
  Cake,
  Check,
  CheckCircle2,
  Eye,
  FileText,
  Gavel,
  HeartHandshake,
  Loader2,
  PenLine,
  Users,
  X,
  XCircle,
} from "lucide-react";
import {
  getAdminStudentApplication,
  reviewStudentApplication,
} from "@/services/studentOnboardingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { toastError, toastSuccess } from "@/lib/toast";
import {
  AGE_OF_MAJORITY,
  APPLICATION_STATUS,
} from "@/constants/studentOnboarding";
import Loader from "@/components/ui/Loader";
import Modal from "@/components/ui/Modal";
import StatusBadge from "@/components/ui/StatusBadge";
import StudentApplicationSummary from "@/components/features/portal/student-onboarding/StudentApplicationSummary";

/**
 * The four decisions an admin can record, and what each one actually does.
 *
 * DRAFT is absent because an unsubmitted application isn't theirs to touch,
 * and the server refuses it.
 *
 * Each option carries its **consequence** rather than only its name, because
 * these four are not equivalent and a list of verbs does not say so.
 * `requiresNotes` mirrors
 * `StudentOnboardingReviewSerializer.NOTES_REQUIRED_FOR`, and `confirm` is set
 * on the two that change what a person may do.
 *
 * **Two things about the copy are specific to this queue.** Approving puts a
 * young person into a cohort full of other young people, so the confirmation
 * names what the reviewer was supposed to have checked — the video against the
 * documents, and that there is a real adult behind an applicant under
 * eighteen. And the notes are read by somebody who may be a child, frequently
 * with a parent beside them, so the hints say so: this is not a note between
 * colleagues.
 *
 * The notes hints are also written against what the server really does with
 * the field: `review_onboarding` stores `review_notes` on the row whichever
 * decision is recorded, and the applicant's own screen prints it — so a note
 * left on "under review" is not private, and saying otherwise would be the one
 * mistake this panel could make.
 *
 * **Rejecting deletes the account**, which is why its copy is as blunt as
 * approval's and why its button names the deletion rather than only the
 * refusal. A student application is only ever created by the public signup
 * form, so the account exists for no reason but this application, and
 * `student_onboarding.services.removes_account_on_rejection` takes it with
 * the refusal. That makes rejection as final as approval and in the opposite
 * direction: there is no row left to reopen, so anything an applicant could
 * fix belongs in "Request changes".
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
      + "included in the email telling them it has been picked up — which goes to "
      + "their guardians too.",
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
      "Required. This is the whole of what they are told to fix. Name the step and "
      + "the problem, and remember a young person reads it.",
    confirm: null,
  },
  {
    value: APPLICATION_STATUS.APPROVED,
    icon: CheckCircle2,
    label: "Approve",
    consequence:
      "Lets them join courses and pathways, opens the rest of their portal, fills the empty parts of their profile and emails them. Final — it cannot be undone here.",
    cta: "Approve application",
    tone: "primary",
    requiresNotes: false,
    notesHint:
      "Optional. Anything you write is included in their approval email, which "
      + "goes to their guardians too.",
    confirm: {
      title: "Let this person join Cool Nerdz?",
      confirmLabel: "Approve",
      tone: "primary",
      message:
        "They'll be able to enrol in courses, buy pathways and take part in live classes and chat rooms alongside other students, many of whom are under eighteen. Check the video is the person the documents describe, that the school and year agree with each other, and — if they are under eighteen — that there is a real guardian with their own email address behind them. Approval is final here: to withdraw it later you suspend the account in Admin → Students.",
    },
  },
  {
    value: APPLICATION_STATUS.REJECTED,
    icon: XCircle,
    label: "Reject",
    consequence:
      "Emails them and their guardians your notes, then deletes the account and "
      + "everything on this application. Final — there is nothing left to reopen.",
    cta: "Reject and delete the account",
    tone: "danger",
    requiresNotes: true,
    notesHint:
      "Required. They read this word for word, and so do their guardians, so say "
      + "what was missing and keep it kind.",
    confirm: {
      title: "Reject this and delete the account?",
      confirmLabel: "Reject and delete",
      tone: "danger",
      message:
        "The account this application created is deleted along with the application, the guardians, the documents, the ID and the video. It will not be in Admin → Students afterwards and there is nothing left to reopen, so if this is something they could put right, send it back for changes instead. They and their guardians are emailed your notes, and they can apply again with the same email address.",
    },
  },
];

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
 * **The age and the guardian are the two entries this has that neither
 * sibling's does.** The age decides whether the guardian entry is a
 * requirement or a courtesy, so it leads; and a guardian row with the
 * applicant's own email on it is the one thing in this flow that is trivially
 * faked, which the server already refuses and which this is the visible half
 * of.
 */
function EvidenceStrip({ application }) {
  const guardians = application.guardians || [];
  const isMinor = application.is_minor !== false;

  const items = [
    {
      icon: Cake,
      label: "Age",
      detail:
        application.age === null || application.age === undefined
          ? "not given"
          : isMinor
            ? `${application.age} — under ${AGE_OF_MAJORITY}`
            : `${application.age} — ${AGE_OF_MAJORITY} or over`,
      ok: application.age !== null && application.age !== undefined,
    },
    {
      icon: Users,
      label: "Parent or guardian",
      detail: guardians.length
        ? `${guardians.length} listed${application.guardian_consent_accepted ? ", agreed" : ", not agreed"}`
        : isMinor
          ? "required, none listed"
          : "not required",
      ok: isMinor
        ? guardians.length > 0 && Boolean(application.guardian_consent_accepted)
        : true,
    },
    // The two identity documents are **one chip whose meaning swaps with the
    // age**, rather than two chips one of which is always greyed out: a
    // minor's ID evidence is the adult's, an adult's is their own, and a
    // reviewer chasing the half that does not apply is chasing an
    // application that is already complete.
    isMinor
      ? {
          icon: BadgeCheck,
          label: "Adult's ID",
          detail: application.has_verified_guardian
            ? "confirmed and attached"
            : guardians.length
              ? "not confirmed or not attached"
              : "no adult listed",
          ok: Boolean(application.has_verified_guardian),
        }
      : {
          icon: FileText,
          label: "Government ID",
          detail: application.has_qualifying_document
            ? "attached"
            : `${application.documents?.length || 0} document${
                (application.documents?.length || 0) === 1 ? "" : "s"
              }, no ID`,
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
      label: "Community commitment",
      detail: application.conduct_declaration_accepted ? "accepted" : "not accepted",
      ok: Boolean(application.conduct_declaration_accepted),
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
 * One student application, in full, with the decision controls under it.
 *
 * The row in the queue is a flattened summary and carries no documents, so the
 * modal fetches the detail itself rather than rendering a half-row — and
 * renders it through the same `StudentApplicationSummary` the applicant saw,
 * so a reviewer is judging what was actually sent.
 */
export default function StudentOnboardingDetailModal({
  isOpen,
  onClose,
  applicationId,
}) {
  const queryClient = useQueryClient();
  // Nothing is pre-selected: the four decisions are not interchangeable, and a
  // dropdown that opens on one of them is a decision somebody can record by
  // pressing the primary button without having made it.
  const [decision, setDecision] = useState(null);
  const [notes, setNotes] = useState("");
  const [fieldError, setFieldError] = useState("");
  const [isConfirmOpen, setIsConfirmOpen] = useState(false);

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["student-onboarding", "admin", applicationId],
    queryFn: async () => (await getAdminStudentApplication(applicationId))?.data,
    enabled: isOpen && Boolean(applicationId),
  });

  const reviewMutation = useMutation({
    mutationFn: (payload) => reviewStudentApplication(applicationId, payload),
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
      await queryClient.invalidateQueries({ queryKey: ["student-onboarding", "admin"] });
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
      title={data?.student?.name || "Student application"}
      subtitle={
        data?.grade_level_display
          ? `${data.grade_level_display} · ${data?.student?.email || ""}`
          : data?.student?.email || "Review this application"
      }
      // Wider than the usual admin dialog because the documents open inside
      // it: a scanned school ID or a PDF page is unreadable at 48rem.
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
            <InfoRow label="School" value={data.school_name} />
            <InfoRow label="Kind of school" value={data.school_type_display} />
            <InfoRow label="Hoping to work on" value={data.interest_pathway} />
            <InfoRow label="Time they can give" value={data.weekly_commitment_display} />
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
            <StudentApplicationSummary application={data} />
          </div>

          {isApproved ? (
            <div className="flex items-center gap-2 rounded-xl border border-cn-p-ok-bg bg-cn-p-ok-bg p-4 text-sm text-cn-p-ok">
              <Check className="h-4 w-4 shrink-0" />
              This student has been approved and can join courses. To withdraw
              their access, suspend the account from Admin → Students.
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
                          name="student-onboarding-decision"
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
                <label htmlFor="student-onboarding-review-notes" className={LABEL_CLASS}>
                  Notes to the applicant{" "}
                  {requiresNotes && <span className="text-cn-p-bad">*</span>}
                </label>
                <textarea
                  id="student-onboarding-review-notes"
                  value={notes}
                  onChange={(event) => {
                    setNotes(event.target.value);
                    setFieldError("");
                  }}
                  disabled={isLocked}
                  rows={4}
                  maxLength={4000}
                  placeholder="The applicant reads this word for word, and it is emailed to them and to their guardians."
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
