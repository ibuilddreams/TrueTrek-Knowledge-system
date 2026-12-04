"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { AlertCircle, CheckCircle2, Loader2, MailCheck, RefreshCw } from "lucide-react";
import { resendVerificationEmail, verifyEmail } from "@/services/authService";
import { useAuth } from "@/hooks/useAuth";
import { toastError, toastSuccess } from "@/lib/toast";
import { ROUTES, getPortalRouteForRole } from "@/constants/routes";
import AuthGateCard from "@/components/ui/AuthGateCard";

const LINK_CLASS = "font-semibold transition text-pine hover:text-moss";

/**
 * The page the "confirm your email" link opens.
 *
 * It confirms **on arrival** rather than behind a button. The person already
 * acted — they clicked a link in their inbox — and asking them to click a
 * second one to complete it is a step that exists only to make the page feel
 * like a form.
 *
 * It is deliberately **not** `useGuestOnlyRoute`, unlike every other screen in
 * this folder. Signup logs the new account straight in, so the usual reader of
 * this page is already signed in, and bouncing them to their portal would mean
 * the link never worked for the people it was written for. The uid/token pair
 * is the credential either way, so who is signed in is beside the point.
 *
 * `useRef` guards the call because React's development double-mount would
 * otherwise verify twice — harmless on the server, which treats a second
 * confirmation as a success, but it would flash a toast twice.
 */
export default function VerifyEmailForm() {
  const searchParams = useSearchParams();
  const { isAuthenticated, role } = useAuth();
  const uid = searchParams.get("uid");
  const token = searchParams.get("token");

  const [state, setState] = useState(uid && token ? "verifying" : "missing");
  const [message, setMessage] = useState("");
  const [isResending, setIsResending] = useState(false);
  const hasRun = useRef(false);

  useEffect(() => {
    if (!uid || !token || hasRun.current) return;
    hasRun.current = true;

    let cancelled = false;
    (async () => {
      try {
        const result = await verifyEmail({ uid, token });
        if (cancelled) return;
        setState("verified");
        setMessage(result.message || "Your email address is confirmed.");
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
  }, [uid, token]);

  // Only offered to somebody signed in, because that is the only person the
  // server will mail — the endpoint takes no address, on purpose.
  const handleResend = useCallback(async () => {
    setIsResending(true);
    try {
      const result = await resendVerificationEmail();
      toastSuccess(result.message || "We've sent you a new confirmation link.");
    } catch (error) {
      toastError(error?.message || "Unable to send a new link. Please try again.");
    } finally {
      setIsResending(false);
    }
  }, []);

  const onwardHref = isAuthenticated ? getPortalRouteForRole(role) : ROUTES.LOGIN;
  const onwardLabel = isAuthenticated ? "Go to your portal" : "Sign in";

  if (state === "missing") {
    return (
      <AuthGateCard
        icon={AlertCircle}
        title="Invalid confirmation link"
        subtitle="This link is missing the part that identifies it. Open the most recent confirmation email and use the link in that."
      >
        <ResendOrSignIn
          isAuthenticated={isAuthenticated}
          isResending={isResending}
          onResend={handleResend}
        />
      </AuthGateCard>
    );
  }

  if (state === "verifying") {
    return (
      <AuthGateCard
        icon={MailCheck}
        title="Confirming your email"
        subtitle="One moment — we're checking your link."
      >
        <p className="flex items-center justify-center gap-2 text-xs font-light text-muted">
          <Loader2 className="h-4 w-4 animate-spin" />
          Confirming&hellip;
        </p>
      </AuthGateCard>
    );
  }

  if (state === "verified") {
    return (
      <AuthGateCard
        icon={CheckCircle2}
        title="Your email is confirmed"
        subtitle="Thanks — we know we can reach you at this address now."
      >
        <div className="space-y-4">
          <div className="flex items-start gap-2.5 rounded-xl border border-sage bg-sage/40 p-3.5 text-xs font-medium text-moss">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{message}</span>
          </div>
          <p className="text-center text-xs font-light text-muted">
            <Link href={onwardHref} className={LINK_CLASS}>
              {onwardLabel}
            </Link>
          </p>
        </div>
      </AuthGateCard>
    );
  }

  return (
    <AuthGateCard
      icon={AlertCircle}
      title="This link didn't work"
      subtitle="Confirmation links expire after a few days, and each one only works for the address it was sent to."
    >
      <div className="space-y-4">
        <div className="flex items-start gap-2.5 rounded-xl border border-line bg-paper p-3.5 text-xs font-medium text-ink">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-muted" />
          <span>{message}</span>
        </div>
        <ResendOrSignIn
          isAuthenticated={isAuthenticated}
          isResending={isResending}
          onResend={handleResend}
        />
      </div>
    </AuthGateCard>
  );
}

function ResendOrSignIn({ isAuthenticated, isResending, onResend }) {
  if (!isAuthenticated) {
    return (
      <p className="text-center text-xs font-light text-muted">
        <Link href={ROUTES.LOGIN} className={LINK_CLASS}>
          Sign in
        </Link>{" "}
        and we&apos;ll send you a new link from Profile &amp; settings.
      </p>
    );
  }

  return (
    <button
      type="button"
      onClick={onResend}
      disabled={isResending}
      className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-pine px-4 py-3 text-sm font-semibold text-white transition hover:bg-moss disabled:cursor-not-allowed disabled:opacity-60"
    >
      {isResending ? (
        <Loader2 className="h-4 w-4 animate-spin" />
      ) : (
        <RefreshCw className="h-4 w-4" />
      )}
      {isResending ? "Sending..." : "Send me a new link"}
    </button>
  );
}
