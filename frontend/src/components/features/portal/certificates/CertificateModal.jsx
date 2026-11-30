"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Printer } from "lucide-react";
import CloseButton from "@/components/ui/CloseButton";
import CertificateSheet from "./CertificateSheet";

/**
 * Print rules for the certificate.
 *
 * Two problems are solved here that `print:` utilities in the markup cannot.
 *
 * **The certificate must be the only thing on the paper.** `window.print()`
 * prints the whole document, so without this the portal's page — nav, tabs,
 * the card grid behind the dialog — comes out around it. Hiding the rest with
 * `visibility: hidden` is the usual trick and is wrong here: hidden elements
 * still occupy their space, so the certificate lands several blank pages in.
 * `display: none` on every *sibling* removes them from the flow entirely,
 * which is only expressible because this dialog is portalled to `document.body`
 * and is therefore a direct child of it.
 *
 * **The sheet is landscape.** `@page` is a document-level rule, so it cannot
 * come from a utility class; it is scoped in time instead — this `<style>`
 * exists only while the dialog is open.
 */
const PRINT_STYLES = `
@media print {
  @page { size: landscape; margin: 12mm; }
  html, body { background: #ffffff !important; }
  body > *:not([data-certificate-print]) { display: none !important; }
  [data-certificate-print] {
    position: static !important;
    inset: auto !important;
    z-index: auto !important;
    padding: 0 !important;
    background: none !important;
    backdrop-filter: none !important;
  }
  [data-certificate-dialog] {
    width: 100% !important;
    max-width: none !important;
    max-height: none !important;
    overflow: visible !important;
    border: 0 !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    background: none !important;
  }
  /* Fill the sheet. The certificate is sized by its content, so on paper it
     otherwise occupies the top half of a landscape page and the bottom half
     comes out blank. 7.3in is Letter's 8.5in less the 12mm margins set above,
     kept a little short so a rounding difference cannot tip it onto a second
     page; the body grows and the issuer line is pushed to the foot. */
  [data-certificate-dialog] article {
    min-height: 7.3in !important;
    display: flex !important;
    flex-direction: column !important;
  }
  [data-certificate-body] {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
  }
  [data-certificate-footer] { margin-top: auto !important; }
}
`;

export default function CertificateModal({ certificate, studentName, onClose }) {
  // `document.body` does not exist during the server render, so the portal is
  // only created after mount — the same guard `ui/AccountMenu` uses.
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  if (!certificate || !mounted) return null;

  return createPortal(
    <div
      data-certificate-print
      // `z-[100]`, not `z-100`. Editor tooling suggests the bare form as the
      // "canonical" class; taking that suggestion silently broke this dialog.
      // With `z-100` uncompiled the overlay falls back to `z-index: auto`, and
      // the portal's `sticky z-20` top bar then paints straight over it. The
      // arbitrary form is also what the rest of the shell uses (`z-[54]`,
      // `z-[55]`), so keep it.
      className="fixed inset-0 z-[100] flex items-center justify-center bg-cn-p-ink/60 p-4 backdrop-blur-md"
    >
      <style dangerouslySetInnerHTML={{ __html: PRINT_STYLES }} />

      {/* Hand-rolled rather than built on `components/ui/Modal`, because the
          whole certificate is a print target and the overlay needs print
          rules of its own. */}
      <div
        data-certificate-dialog
        className="relative max-h-[90vh] w-full max-w-4xl overflow-y-auto rounded-cn-p border border-cn-p-line bg-cn-p-card shadow-cn-p"
      >
        <CloseButton
          onClick={onClose}
          className="absolute top-4 right-4 z-10 grid h-10 w-10 place-items-center rounded-cn-p-sm bg-cn-p-page text-cn-p-ink-2 transition-colors duration-150 hover:bg-cn-p-line hover:text-cn-p-ink print:hidden"
          title="Close certificate"
        />

        <div className="p-4 sm:p-7 print:p-0">
          <CertificateSheet certificate={certificate} studentName={studentName} />

          <div className="mt-6 flex justify-center print:hidden">
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex h-11 items-center justify-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-[18px] text-sm font-semibold text-white transition-colors duration-150 hover:bg-cn-p-accent-hover"
            >
              <Printer className="h-4 w-4" />
              Print / save as PDF
            </button>
          </div>
        </div>
      </div>
    </div>,
    document.body,
  );
}
