"use client";

import { useState } from "react";
import { AlertCircle, Award, RefreshCw } from "lucide-react";
import { useStudentCertificates } from "@/hooks/student/useStudentCertificates";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { formatDate } from "@/lib/adminFormatters";
import Loader from "@/components/ui/Loader";
import PortalCard from "../shell/PortalCard";
import { PortalButton, PortalEmpty, PortalPageHead } from "../shell/PortalUI";
import CertificateModal from "../certificates/CertificateModal";

// The design's `SP.certificates`: a grid of cards, each previewing the
// certificate itself rather than describing it in a row of metadata. The
// preview is the point — it is the thing being awarded, so the card shows it.

/**
 * A thumbnail of the certificate itself — the cobalt masthead, the recipient's
 * name, the course — in the same language as `CertificateSheet`, which is what
 * the "View" button opens.
 *
 * It is a scaled-down likeness rather than a reuse of `CertificateSheet`: that
 * component carries a score plate, a fact strip and an issuer line that are
 * illegible at card width, and rendering it at 1056px behind a CSS transform
 * costs a resize observer to earn a preview nobody reads the small print of.
 * The pieces drawn here are the ones that survive the size. Keep the two in
 * step when the sheet's masthead or type changes, or the card stops looking
 * like the thing it opens.
 */
function CertificateFace({ courseTitle, studentName }) {
  return (
    <div className="overflow-hidden rounded-cn-p-sm border border-cn-p-line bg-white">
      <div className="flex items-center justify-between gap-3 bg-cn-p-accent px-4 py-3">
        <img
          src="/images/coolnerdz-wordmark-white.png"
          alt=""
          aria-hidden="true"
          width={480}
          height={115}
          className="h-[15px] w-auto object-contain"
        />
        <span className="text-[10px] font-bold tracking-[0.16em] text-white uppercase">
          Certificate
        </span>
      </div>

      <div className="px-4 pt-3.5 pb-4">
        <span className="text-[10px] font-bold tracking-[0.16em] text-cn-p-muted uppercase">
          Awarded to
        </span>
        {studentName && (
          <b className="mt-1 block truncate text-base leading-tight font-extrabold tracking-[-0.02em] text-cn-p-ink">
            {studentName}
          </b>
        )}
        <div aria-hidden="true" className="mt-2 h-[2px] w-10 bg-cn-p-accent" />
        <span className="mt-2.5 line-clamp-2 block text-xs leading-snug font-semibold text-cn-p-ink-2">
          {courseTitle}
        </span>
      </div>
    </div>
  );
}

export default function CertificatesTab({ studentName }) {
  const [openCertificate, setOpenCertificate] = useState(null);
  const {
    data: certificates = [],
    isLoading,
    isError,
    error,
    refetch,
  } = useStudentCertificates();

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
                <CertificateFace
                  courseTitle={course.title}
                  studentName={studentName}
                />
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
