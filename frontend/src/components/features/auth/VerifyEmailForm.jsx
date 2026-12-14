"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Loader2,
  MailCheck,
  RefreshCw,
} from "lucide-react";
import {
  requestVerificationEmail,
  resendVerificationEmail,
  verifyEmail,
} from "@/services/authService";
import { useAuth } from "@/hooks/useAuth";
import { toastError, toastSuccess } from "@/lib/toast";
import { ROUTES, getPortalRouteForRole } from "@/constants/routes";

// The cobalt system, as /login and /signup either side of it use it. This
// page used to be porcelain (`AuthGateCard`, cream and pine), which was a
// leftover: it is the third screen of signing up, and a visitor who has just
// come from the cobalt apply form should not land on a page from a different
// product.
const CARD =
  "grid gap-6 rounded-cn-lg border border-cn-rule bg-white p-10 shadow-cn-2";
const BADGE = "grid h-14 w-14 place-items-center rounded-full";
const TITLE =
  "text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-ink";
const PRIMARY_BUTTON =
  "inline-flex h-[50px] w-full items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white no-underline shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:opacity-70";
const SECONDARY_BUTTON =
  "inline-flex h-[50px] w-full items-center justify-center gap-2 rounded-cn-sm border border-cn-muted bg-white px-6 text-cn-base font-semibold text-cn-ink transition-colors duration-150 enabled:hover:border-cn-ink-2 disabled:opacity-70";
const FIELD =
  "h-[50px] w-full rounded-cn-sm border border-cn-muted bg-white px-4 text-cn-ink transition-colors duration-150 hover:border-cn-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent";

/** How long the confirmation is left on screen before the app takes over. */
const HANDOVER_MS = 1800;

function Shell({ children }) {
  return (
    <section className="py-16">
      <div className="cn-container max-w-[560px]">{children}</div>
    </section>
  );
}

/**
 * The page the "confirm your email" link opens — and a step *inside* an
 * application already under way rather than a gate in front of one.
 *
 * It confirms **on arrival** rather than behind a button. The person already
 * acted by clicking a link in their inbox, and asking them to click a second
 * one exists only to make the page feel like a form.
 *
 * **Nobody is ever asked to sign in again here**, and the two readers who
 * reach it get there differently. The usual one applied in this browser and
 * is already signed in: the click confirms the address under them and this
 * hands them straight back to their application. The other read their mail
 * somewhere else — another browser, a phone — and arrives with no session,
 * so the server issues one off the link itself (`VerifyEmailView`: only on
 * the click that actually confirms, only for an account that may sign in),
 * `verifyEmail` writes the cookies and `adoptSession` tells Redux. Either
 * way the next screen is the portal, where the onboarding gate opens the
 * application at the step they had reached.
 *
 * It is deliberately **not** `useGuestOnlyRoute`, unlike every other screen
 * in this folder: that hook would bounce the signed-in reader — who is the
 * common case — off the page before it had confirmed anything. The
 * uid/token pair is the credential, signed in or not.
 *
 * `useRef` guards the call because React's development double-mount would
 * otherwise verify twice — harmless on the server, which treats a second
 * confirmation as a success, but the second one returns no session and would
 * overwrite the first answer.
 */
export default function VerifyEmailForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { isAuthenticated, role, adoptSession } = useAuth();
  const uid = searchParams.get("uid");
  const token = searchParams.get("token");

  const [state, setState] = useState(uid && token ? "verifying" : "missing");
  const [message, setMessage] = useState("");
  // Confirmed just now, or confirmed some time before this click. The server
  // tells the two apart (`VerifyEmailView`) and they are different facts: a
  // replay of a link that already did its job must not congratulate somebody
  // on something that happened last week, because the one reader who needs to
  // notice is the one who opened an *old* link believing it was the new one.
  const [alreadyVerified, setAlreadyVerified] = useState(false);
  const [session, setSession] = useState(null);
  const [isResending, setIsResending] = useState(false);
  // Only used by the signed-out path — the signed-in endpoint takes no
  // address, on purpose.
  const [resendEmail, setResendEmail] = useState("");
  const hasRun = useRef(false);

  useEffect(() => {
    if (!uid || !token || hasRun.current) return;
    hasRun.current = true;

    let cancelled = false;
    (async () => {
      try {
        const result = await verifyEmail({ uid, token });
        if (cancelled) return;
        if (result.signedIn) {
          adoptSession(result.user);
          setSession(result.user);
        }
        setAlreadyVerified(Boolean(result.alreadyVerified));
        setState("verified");
        setMessage(
          result.message ||
            (result.alreadyVerified
              ? "This email address was already confirmed."
              : "Your email address is confirmed."),
        );
      } catch (error) {
        if (cancelled) return;
        setState("failed");
        setMessage(
          error?.message || "This confirmation link is invalid or has expired.",
        );
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [uid, token, adoptSession]);

  // Where the person goes next, and the reason it is the portal rather than a
  // named wizard route: each role's onboarding gate sits in front of its own
  // portal and opens the application there, so one destination serves a
  // student, a teacher and an advisor without this page having to know which
  // wizard belongs to whom.
  const onwardRole = session?.role || role;
  const onwardHref =
    session || isAuthenticated ? getPortalRouteForRole(onwardRole) : ROUTES.LOGIN;

  // Handed over automatically, with the confirmation left up long enough to
  // read. An immediate replace would flash this screen and look like a
  // glitch; leaving it until a click would be the extra step this whole page
  // exists to remove.
  //
  // **On a session of any provenance**, not only one this page just minted.
  // The common reader applied in this browser and is already signed in, so
  // their click returns a confirmation and no tokens — parking them behind a
  // "Go to your portal" button would be the one manual step left in a flow
  // whose whole point is that there are none.
  const hasSession = Boolean(session) || isAuthenticated;

  useEffect(() => {
    if (state !== "verified" || !hasSession) return;
    const timer = setTimeout(() => router.replace(onwardHref), HANDOVER_MS);
    return () => clearTimeout(timer);
  }, [state, hasSession, onwardHref, router]);

  const handleResend = useCallback(async () => {
    setIsResending(true);
    try {
      // Two endpoints, chosen by who is asking, and the difference is not
      // cosmetic: the signed-in one mails the caller's own address and
      // answers honestly, while the public one takes an address and must
      // answer every address identically or it becomes a way to find out
      // which accounts exist. Somebody whose link expired before they ever
      // signed in needs the second, which is why it exists.
      const result = isAuthenticated
        ? await resendVerificationEmail()
        : await requestVerificationEmail(resendEmail.trim());
      toastSuccess(result.message || "We've sent you a new confirmation link.");
    } catch (error) {
      toastError(error?.message || "Unable to send a new link. Please try again.");
    } finally {
      setIsResending(false);
    }
  }, [isAuthenticated, resendEmail]);

  if (state === "missing") {
    return (
      <Shell>
        <div className={CARD}>
          <span className={`${BADGE} bg-[#fdecec] text-[#b91c1c]`}>
            <AlertCircle className="h-7 w-7" />
          </span>
          <div>
            <h1 className={TITLE}>That link is incomplete.</h1>
            <p className="mt-3 text-cn-ink-2">
              It is missing the part that identifies it. Open the most recent
              confirmation email and use the link in that one.
            </p>
          </div>
          <ResendOrSignIn
            isAuthenticated={isAuthenticated}
            isResending={isResending}
            onResend={handleResend}
            email={resendEmail}
            onEmailChange={setResendEmail}
          />
        </div>
      </Shell>
    );
  }

  if (state === "verifying") {
    return (
      <Shell>
        <div className={CARD}>
          <span className={`${BADGE} bg-cn-paper-3 text-cn-accent`}>
            <MailCheck className="h-7 w-7" />
          </span>
          <div>
            <h1 className={TITLE}>Confirming your email.</h1>
            <p className="mt-3 text-cn-ink-2">
              One moment — we&apos;re checking your link.
            </p>
          </div>
          <p className="flex items-center gap-2 text-cn-sm text-cn-muted">
            <Loader2 className="h-4 w-4 animate-spin" />
            Confirming&hellip;
          </p>
        </div>
      </Shell>
    );
  }

  if (state === "verified") {
    return (
      <Shell>
        <div className={CARD}>
          <span className={`${BADGE} bg-cn-paper-3 text-cn-accent`}>
            <CheckCircle2 className="h-7 w-7" />
          </span>
          <div>
            <h1 className={TITLE}>
              {alreadyVerified
                ? "Already confirmed."
                : hasSession
                  ? "You're all set."
                  : "Your email is confirmed."}
            </h1>
            <p className="mt-3 text-cn-ink-2">
              {alreadyVerified
                ? hasSession
                  ? "This address was confirmed already, so there was nothing left to do. Taking you back to your application now."
                  : "This address was confirmed already, so there was nothing left to do."
                : hasSession
                  ? "Your email is confirmed. Taking you back to your application now."
                  : message}
            </p>
          </div>

          {hasSession ? (
            <>
              <Link href={onwardHref} className={PRIMARY_BUTTON}>
                Continue to your application
                <ArrowRight className="h-[18px] w-[18px]" />
              </Link>
              <p className="flex items-center justify-center gap-2 text-cn-sm text-cn-muted">
                <Loader2 className="h-4 w-4 animate-spin" />
                Opening it now&hellip;
              </p>
            </>
          ) : (
            <>
              {/* No session anywhere: this link had already been used, so it
                  is spent as a way in, and this browser was never signed in.
                  Signing in is the honest next step rather than a button
                  that cannot do what it says. */}
              <Link href={onwardHref} className={PRIMARY_BUTTON}>
                Sign in to continue
                <ArrowRight className="h-[18px] w-[18px]" />
              </Link>
              <p className="text-center text-cn-sm text-cn-muted">
                Sign in with the email and password you chose, and your
                application opens where you left it.
              </p>
            </>
          )}
        </div>
      </Shell>
    );
  }

  return (
    <Shell>
      <div className={CARD}>
        <span className={`${BADGE} bg-[#fdecec] text-[#b91c1c]`}>
          <AlertCircle className="h-7 w-7" />
        </span>
        <div>
          <h1 className={TITLE}>This link didn&apos;t work.</h1>
          <p className="mt-3 text-cn-ink-2">
            Confirmation links expire after a few days, each one only works for
            the address it was sent to, and asking for a new one replaces the
            last — so if you have more than one email from us, open the link in
            the most recent.
          </p>
        </div>
        <p className="rounded-cn-sm border border-cn-rule bg-cn-paper-2 px-4 py-3 text-cn-sm text-cn-ink-2">
          {message}
        </p>
        <ResendOrSignIn
          isAuthenticated={isAuthenticated}
          isResending={isResending}
          onResend={handleResend}
          email={resendEmail}
          onEmailChange={setResendEmail}
        />
      </div>
    </Shell>
  );
}

/**
 * The way out of a link that did not work.
 *
 * **The signed-out case is the one that matters.** The reader who opened an
 * expired link in a browser that was never signed in cannot ask for another
 * from Profile & settings — which is exactly what this used to tell them to
 * do, and it was a dead end. They give the address instead, and the server
 * answers every address the same way, so nothing here says which accounts
 * exist.
 */
function ResendOrSignIn({
  isAuthenticated,
  isResending,
  onResend,
  email,
  onEmailChange,
}) {
  if (!isAuthenticated) {
    return (
      <div className="grid gap-3 border-t border-cn-rule pt-6">
        <label
          htmlFor="verify-resend-email"
          className="text-cn-sm font-semibold text-cn-ink"
        >
          Your email address
        </label>
        <input
          id="verify-resend-email"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          onChange={(event) => onEmailChange(event.target.value)}
          className={FIELD}
        />
        <button
          type="button"
          onClick={onResend}
          disabled={isResending || !email.trim()}
          className={SECONDARY_BUTTON}
        >
          {isResending ? (
            <Loader2 className="h-[18px] w-[18px] animate-spin" />
          ) : (
            <RefreshCw className="h-[18px] w-[18px]" />
          )}
          {isResending ? "Sending..." : "Send me a new link"}
        </button>
        <p className="text-center text-cn-sm text-cn-muted">
          Already confirmed?{" "}
          <Link
            href={ROUTES.LOGIN}
            className="font-semibold text-cn-accent no-underline hover:underline"
          >
            Sign in
          </Link>
        </p>
      </div>
    );
  }

  return (
    <button
      type="button"
      onClick={onResend}
      disabled={isResending}
      className={SECONDARY_BUTTON}
    >
      {isResending ? (
        <Loader2 className="h-[18px] w-[18px] animate-spin" />
      ) : (
        <RefreshCw className="h-[18px] w-[18px]" />
      )}
      {isResending ? "Sending..." : "Send me a new link"}
    </button>
  );
}
