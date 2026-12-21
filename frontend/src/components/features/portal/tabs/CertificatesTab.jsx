"use client";

import { useState } from "react";
import { AlertCircle, Award, RefreshCw } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { useStudentCertificates } from "@/hooks/student/useStudentCertificates";
import { getMyMarketing } from "@/services/marketingService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDate } from "@/lib/adminFormatters";
import Loader from "@/components/ui/Loader";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalEmpty, PortalPageHead } from "../shell/PortalUI";
import CertificateModal from "../certificates/CertificateModal";
import CertificateSheet from "../certificates/CertificateSheet";

// The design's `SP.certificates`: a grid of cards, each previewing the
// certificate itself rather than describing it in a row of metadata. The
// preview is the point — it is the thing being awarded, so the card shows it.
//
// It is the real `CertificateSheet`, not a likeness of one. That used to be a
// second component drawing a smaller version of the same masthead, because
// the sheet was laid out in page-sized type that could not survive card
// width; the sheet now scales off its own container (`.cn-cert` in
// `globals.css`), so rendering it here costs one more SVG and guarantees the
// card looks like the document it opens. It is marked `aria-hidden`:
// the certificate's words are already on the card beside it, and a
// screen reader reading each thumbnail in full would bury the View button.
// It holds nothing focusable, so `aria-hidden` alone is enough to take it out
// of the accessibility tree.

export default function CertificatesTab({ studentName }) {
  const [openCertificate, setOpenCertificate] = useState(null);
  const {
    data: certificates = [],
    isLoading,
    isError,
    error,
    refetch,
  } = useStudentCertificates();
  const { data: marketing } = useQuery({
    queryKey: ["my-marketing"],
    queryFn: async () => (await getMyMarketing())?.data || null,
  });
  const credentials = marketing?.credentials || [];

  if (isLoading) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center" aria-busy="true">
        <Loader fullScreen={false} tone="portal" label="Loading your certificates..." />
      </div>
    );
  }

  if (isError) {
    return (
      <PortalCard className="mx-auto max-w-lg p-10 text-center">
        <span className="mx-auto mb-4 grid h-12 w-12 place-items-center rounded-cn-p-sm bg-cn-p-bad-bg text-cn-p-bad">
          <AlertCircle className="h-6 w-6" />
        </span>
        <h2 className="mb-2 text-xl font-bold tracking-[-0.015em] text-cn-p-ink">
          Failed to load certificates
        </h2>
        <p className="mb-6 text-sm text-cn-p-ink-2">
          {getApiErrorMessage(error, "Unable to load your certificates.")}
        </p>
        <PortalButton onClick={() => refetch()}>
          <RefreshCw className="h-4 w-4" />
          Retry
        </PortalButton>
      </PortalCard>
    );
  }

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Certificates"
        subtitle="Issued automatically when you finish every lesson, assignment and quiz in a course."
      />

      {credentials.length > 0 && (
        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {credentials.map((credential) => {
            const certificate = {
              id: credential.code,
              course: {
                title: credential.pathway,
                code: credential.code,
                pathway: "Pathway credential",
                level: `${Number(credential.completion_percent).toFixed(0)}%`,
              },
              instructor: "",
              completed_at: credential.issued_at,
            };
            return (
              <PortalCard key={credential.code} className="flex flex-col gap-3 p-5">
                <div aria-hidden="true" className="overflow-hidden rounded-cn-p-sm border border-cn-p-line">
                  <CertificateSheet certificate={certificate} studentName={studentName} />
                </div>
                <div className="flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <b className="block truncate text-sm font-semibold text-cn-p-ink">{credential.pathway}</b>
                    <span className="text-xs text-cn-p-muted">Credential {credential.code}</span>
                  </div>
                  <PortalButton variant="sec" size="sm" onClick={() => setOpenCertificate(certificate)}>
                    Print
                  </PortalButton>
                </div>
                <button
                  type="button"
                  className="self-start text-xs font-semibold text-cn-p-accent"
                  onClick={() => navigator.clipboard?.writeText(credential.code)}
                >
                  Share credential code
                </button>
              </PortalCard>
            );
          })}
        </div>
      )}

      {certificates.length === 0 ? (
        <PortalCard>
          <PortalEmpty
            icon={Award}
            title="No certificates yet"
            text="Finish a course to earn your first certificate."
          />
        </PortalCard>
      ) : (
        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {certificates.map((certificate) => {
            const course = certificate.course || {};
            return (
              <PortalCard key={certificate.id} className="flex flex-col gap-3 p-5">
                <div
                  aria-hidden="true"
                  className="overflow-hidden rounded-cn-p-sm border border-cn-p-line"
                >
                  <CertificateSheet
                    certificate={certificate}
                    studentName={studentName}
                  />
                </div>
                <div className="flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <b className="block truncate text-sm font-semibold text-cn-p-ink">
                      {course.category || "Course"}
                    </b>
                    <span className="text-xs text-cn-p-muted">
                      Issued {formatDate(certificate.completed_at)}
                    </span>
                  </div>
                  <PortalButton
                    variant="sec"
                    size="sm"
                    onClick={() => setOpenCertificate(certificate)}
                  >
                    View
                  </PortalButton>
                </div>
              </PortalCard>
            );
          })}
        </div>
      )}

      <CertificateModal
        certificate={openCertificate}
        studentName={studentName}
        onClose={() => setOpenCertificate(null)}
      />
    </div>
  );
}
