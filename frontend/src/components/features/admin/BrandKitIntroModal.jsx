"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Handshake } from "lucide-react";
import {
  downloadBrandKitDocument,
  getSharedBrandKit,
  updateBrandKitIntro,
} from "@/services/brandValidatorService";
import { INTRO_STATUS_OPTIONS } from "@/lib/brandKit";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDateTime } from "@/lib/adminFormatters";
import { toastError, toastSuccess } from "@/lib/toast";
import Modal from "@/components/ui/Modal";
import Loader from "@/components/ui/Loader";
import SearchableSelect from "@/components/ui/SearchableSelect";
import BrandKitPreview from "@/components/features/portal/brand/BrandKitPreview";
import { PortalButton } from "@/components/features/portal/shell/PortalUI";

/**
 * One student's request to be introduced to businesses.
 *
 * The kit itself is rendered by the **student's own** `BrandKitPreview`, so a
 * reviewer is looking at exactly what the athlete is about to send — the same
 * reason `TeacherOnboardingTab`'s modal renders the applicant's own summary
 * component.
 *
 * The only thing writable here is where the request has got to and the note
 * the student reads back. Everything else on the row is their answers or the
 * model's output, and neither is an admin's to rewrite.
 */
export default function BrandKitIntroModal({ kitId, isOpen, onClose }) {
  const queryClient = useQueryClient();
  const [introStatus, setIntroStatus] = useState("");
  const [teamNotes, setTeamNotes] = useState("");
  const [isDownloading, setIsDownloading] = useState(false);

  const { data: kit, isLoading } = useQuery({
    queryKey: ["admin-brand-kit", kitId],
    queryFn: async () => {
      const response = await getSharedBrandKit(kitId);
      return response?.data || null;
    },
    enabled: isOpen && Boolean(kitId),
  });

  useEffect(() => {
    if (!kit) return;
    setIntroStatus(kit.intro_status || "");
    setTeamNotes(kit.team_notes || "");
  }, [kit]);

  // Behind the same owner check the student's own download is, which an
  // admin passes only once the kit has been shared with us — so the file is
  // fetched as a blob rather than linked to.
  const handleDownload = async () => {
    if (isDownloading) return;
    setIsDownloading(true);
    try {
      const { blob, filename } = await downloadBrandKitDocument(kitId);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename || "media-kit.pdf";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      toastError(getApiErrorMessage(error, "Couldn't download this media kit."));
    } finally {
      setIsDownloading(false);
    }
  };

  const saveMutation = useMutation({
    mutationFn: () => updateBrandKitIntro(kitId, { introStatus, teamNotes }),
    onSuccess: () => {
      toastSuccess("Updated — the student has been told.");
      queryClient.invalidateQueries({ queryKey: ["admin-brand-kits"] });
      queryClient.invalidateQueries({ queryKey: ["admin-brand-kit", kitId] });
      onClose();
    },
    onError: (error) =>
      toastError(getApiErrorMessage(error, "Unable to update this request.")),
  });

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      icon={Handshake}
      title={kit?.athlete_name || "Brand kit"}
      subtitle={kit ? `${kit.student_name || kit.student_email}` : undefined}
      maxWidth="max-w-4xl"
    >
      {isLoading || !kit ? (
        <div className="py-10">
          <Loader fullScreen={false} tone="cobalt" label="Loading this kit..." />
        </div>
      ) : (
        <div className="space-y-5">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3">
              <p className="text-[11px] font-semibold text-cn-p-ink-2">Review score</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums text-cn-p-ink">
                {typeof kit.review?.overall_score === "number"
                  ? `${kit.review.overall_score}/100`
                  : "—"}
              </p>
              {kit.review?.verdict && (
                <p className="mt-0.5 text-[11px] text-cn-p-ink-2">{kit.review.verdict}</p>
              )}
            </div>
            <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3">
              <p className="text-[11px] font-semibold text-cn-p-ink-2">Asked</p>
              <p className="mt-1 text-[13px] text-cn-p-ink">
                {kit.shared_at ? formatDateTime(kit.shared_at) : "—"}
              </p>
            </div>
            <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3">
              <p className="text-[11px] font-semibold text-cn-p-ink-2">Their kit</p>
              {kit.has_pdf ? (
                <button
                  type="button"
                  onClick={handleDownload}
                  disabled={isDownloading}
                  className="mt-1 inline-flex items-center gap-1.5 text-[13px] font-semibold text-cn-p-accent hover:underline disabled:opacity-50"
                >
                  <Download className="h-3.5 w-3.5" />
                  {isDownloading ? "Preparing..." : "Download the PDF"}
                </button>
              ) : (
                <p className="mt-1 text-[13px] text-cn-p-ink-2">No PDF</p>
              )}
            </div>
          </div>

          {kit.share_message && (
            <div className="rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-4">
              <p className="mb-1.5 text-[11px] font-semibold text-cn-p-ink-2">
                What they asked for
              </p>
              <p className="text-[13px] leading-relaxed whitespace-pre-line text-cn-p-ink">
                {kit.share_message}
              </p>
            </div>
          )}

          <BrandKitPreview kit={kit} />

          <div className="rounded-cn-p-sm border border-cn-p-line p-4">
            <div className="grid gap-4 sm:grid-cols-[minmax(0,14rem)_minmax(0,1fr)]">
              <div>
                <label className="mb-1.5 block text-[11px] font-semibold text-cn-p-ink-2">
                  Where this has got to
                </label>
                <SearchableSelect
                  tone="cobalt"
                  size="lg"
                  options={INTRO_STATUS_OPTIONS}
                  value={introStatus}
                  onChange={setIntroStatus}
                  placeholder="Choose a status"
                />
              </div>
              <div>
                <label
                  htmlFor="brand-kit-team-notes"
                  className="mb-1.5 block text-[11px] font-semibold text-cn-p-ink-2"
                >
                  Note for the student
                </label>
                <textarea
                  id="brand-kit-team-notes"
                  rows={3}
                  maxLength={4000}
                  value={teamNotes}
                  onChange={(event) => setTeamNotes(event.target.value)}
                  placeholder="They read this exactly as you write it."
                  className="w-full resize-none rounded-cn-p-sm border border-cn-p-line bg-cn-p-card px-3.5 py-2.5 text-sm text-cn-p-ink placeholder:text-cn-p-muted focus:border-cn-p-accent focus:ring-2 focus:ring-cn-p-accent/30 focus:outline-none"
                />
              </div>
            </div>

            <div className="mt-4 flex justify-end gap-2.5">
              <PortalButton variant="sec" size="sm" onClick={onClose}>
                Cancel
              </PortalButton>
              <PortalButton
                size="sm"
                onClick={() => saveMutation.mutate()}
                disabled={!introStatus || saveMutation.isPending}
              >
                {saveMutation.isPending ? "Saving..." : "Save and tell them"}
              </PortalButton>
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
}
