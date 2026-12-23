"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Cookie } from "lucide-react";
import { COOKIE_CONSENT_EVENT } from "@/constants/cookies";
import { ROUTES } from "@/constants/routes";
import { readCookieConsent, saveCookieConsent } from "@/lib/cookieConsent";

export default function CookieConsent() {
  const [ready, setReady] = useState(false);
  const [choice, setChoice] = useState(null);
  const [open, setOpen] = useState(false);
  const [showDetails, setShowDetails] = useState(false);

  useEffect(() => {
    const saved = readCookieConsent();
    setChoice(saved);
    setOpen(!saved);
    setReady(true);

    const openPreferences = () => {
      setShowDetails(true);
      setOpen(true);
    };
    window.addEventListener(COOKIE_CONSENT_EVENT, openPreferences);
    return () => window.removeEventListener(COOKIE_CONSENT_EVENT, openPreferences);
  }, []);

  if (!ready || !open) return null;

  const choose = (next) => {
    saveCookieConsent(next);
    setChoice(next);
    setShowDetails(false);
    setOpen(false);
  };

  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-0 z-[80] p-4 sm:p-6">
      <section
        role="dialog"
        aria-labelledby="cookie-consent-title"
        aria-describedby="cookie-consent-copy"
        className="pointer-events-auto mr-auto ml-0 w-full max-w-[440px] rounded-cn-lg border border-cn-rule bg-white p-5 shadow-cn-3"
      >
        <div className="flex items-start gap-3">
          <span className="grid h-10 w-10 flex-none place-items-center rounded-cn-sm bg-cn-paper-3 text-cn-accent">
            <Cookie className="h-5 w-5" aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <h2
              id="cookie-consent-title"
              className="text-cn-base font-bold tracking-[-0.015em] text-cn-ink"
            >
              Cookie preferences
            </h2>
            <p id="cookie-consent-copy" className="mt-1 text-cn-sm leading-[1.55] text-cn-ink-2">
              We use cookies to keep you signed in and to remember this choice.
              Read our{" "}
              <Link
                href={ROUTES.PRIVACY}
                className="font-semibold text-cn-accent no-underline hover:underline"
              >
                privacy policy
              </Link>
              .
            </p>
          </div>
        </div>

        {showDetails && (
          <div className="mt-4 grid gap-3 rounded-cn-sm bg-cn-paper-2 p-3 text-cn-sm text-cn-ink-2">
            <p>
              <span className="font-semibold text-cn-ink">Needed cookies.</span>{" "}
              These keep your account signed in on this device.
            </p>
            <p>
              <span className="font-semibold text-cn-ink">Choice cookie.</span>{" "}
              This remembers whether you accepted or rejected cookies.
            </p>
            {choice && (
              <p>
                Current choice: {choice === "accepted" ? "Accepted" : "Rejected"}.
              </p>
            )}
          </div>
        )}

        <div className="mt-4 flex flex-col gap-3 sm:flex-row">
          <button
            type="button"
            onClick={() => choose("rejected")}
            className="inline-flex h-11 w-full items-center justify-center rounded-cn-sm border border-cn-rule bg-white px-5 text-cn-sm font-semibold text-cn-ink transition-[border-color,transform] duration-150 hover:-translate-y-px hover:border-cn-ink sm:flex-1"
          >
            Reject
          </button>
          <button
            type="button"
            onClick={() => choose("accepted")}
            className="inline-flex h-11 w-full items-center justify-center rounded-cn-sm bg-cn-accent px-5 text-cn-sm font-semibold text-white transition-[background-color,transform] duration-150 hover:-translate-y-px hover:bg-cn-accent-2 sm:flex-1"
          >
            Accept
          </button>
        </div>

        <button
          type="button"
          onClick={() => setShowDetails((value) => !value)}
          className="mt-3 text-cn-sm font-semibold text-cn-ink-2 underline-offset-2 hover:text-cn-ink hover:underline"
        >
          Cookie preferences
        </button>
      </section>
    </div>
  );
}
