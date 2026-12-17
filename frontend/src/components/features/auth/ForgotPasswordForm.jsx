"use client";

import { useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowRight, MailCheck } from "lucide-react";
import { forgotPassword } from "@/services/authService";
import { useGuestOnlyRoute } from "@/hooks/useGuestOnlyRoute";
import { toastError } from "@/lib/toast";
import { ROUTES } from "@/constants/routes";
import Loader from "@/components/ui/Loader";
import AuthArtPanel from "@/components/features/auth/AuthArtPanel";

// Same field / label / primary control language as /login — this page used
// to sit on the old porcelain AuthGateCard, which looked like a different
// product next to the cobalt navbar and login form.
const FIELD =
  "h-[50px] w-full rounded-cn-sm border border-cn-muted bg-white px-4 text-cn-ink transition-colors duration-150 hover:border-cn-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent";
const LABEL = "text-cn-sm font-semibold text-cn-ink";
const PRIMARY_BUTTON =
  "inline-flex h-[52px] w-full items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:opacity-70";

function validateEmail(email) {
  if (!email.trim()) {
    return "Email address is required.";
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
    return "Enter a valid email address.";
  }
  return "";
}

export default function ForgotPasswordForm() {
  const { shouldBlock, isAuthenticated } = useGuestOnlyRoute();
  const [email, setEmail] = useState("");
  const [emailError, setEmailError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");

  if (shouldBlock) {
    return (
      <Loader
        tone="cobalt"
        label={isAuthenticated ? "Redirecting..." : "Checking Session..."}
      />
    );
  }

  const handleChange = (event) => {
    setEmail(event.target.value);
    setEmailError("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const error = validateEmail(email);
    if (error) {
      setEmailError(error);
      return;
    }

    setIsSubmitting(true);
    try {
      const message = await forgotPassword({ email: email.trim() });
      setSuccessMessage(
        message ||
          "If an account exists with this email address, a password reset link has been sent.",
      );
    } catch (error) {
      toastError(
        error?.message || "Unable to send the reset link. Please try again.",
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <section className="pt-6">
      <div className="cn-container grid min-h-[calc(100svh-var(--cn-nav-h)-48px)] gap-10 grid-cols-[minmax(0,1fr)_minmax(0,1fr)] max-[60rem]:grid-cols-[minmax(0,1fr)]">
        <AuthArtPanel className="min-h-[560px] rounded-cn-lg max-[60rem]:min-h-[280px]" />

        <div className="grid place-items-center py-10">
          <div className="grid w-[min(440px,100%)] gap-6">
            <div>
              <h1 className="text-cn-3xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-ink">
                Forgot your password?
              </h1>
              <p className="mt-3 text-cn-ink-2">
                Enter your email address and we&apos;ll send you a link to
                reset it.
              </p>
            </div>

            <form onSubmit={handleSubmit} className="grid gap-6">
              <div className="grid gap-1">
                <label htmlFor="input-forgot-password-email" className={LABEL}>
                  Email
                </label>
                <input
                  id="input-forgot-password-email"
                  type="email"
                  required
                  autoComplete="email"
                  placeholder="you@example.com"
                  className={FIELD}
                  value={email}
                  onChange={handleChange}
                  aria-invalid={Boolean(emailError)}
                />
                {emailError && (
                  <p
                    role="alert"
                    className="flex items-start gap-2 text-cn-sm text-[#b91c1c]"
                  >
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{emailError}</span>
                  </p>
                )}
              </div>

              {successMessage && (
                <p
                  role="status"
                  className="flex items-start gap-2.5 rounded-cn-sm border border-cn-rule bg-cn-paper-2 px-4 py-3 text-cn-sm text-cn-ink"
                >
                  <MailCheck className="mt-0.5 h-4 w-4 shrink-0 text-cn-accent" />
                  <span>{successMessage}</span>
                </p>
              )}

              <button
                id="submit-forgot-password-btn"
                type="submit"
                disabled={isSubmitting}
                className={PRIMARY_BUTTON}
              >
                {isSubmitting ? "Sending..." : "Send reset link"}
                {!isSubmitting && <ArrowRight className="h-[18px] w-[18px]" />}
              </button>
            </form>

            <p className="text-center text-cn-sm text-cn-muted">
              Remembered it?{" "}
              <Link
                href={ROUTES.LOGIN}
                className="font-semibold text-cn-accent no-underline hover:underline"
              >
                Back to sign in
              </Link>
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
