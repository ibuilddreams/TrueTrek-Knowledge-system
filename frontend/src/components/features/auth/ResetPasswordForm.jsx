"use client";

import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { AlertCircle, ArrowRight, CheckCircle2 } from "lucide-react";
import { resetPassword } from "@/services/authService";
import { useAuth } from "@/hooks/useAuth";
import { toastError, toastSuccess } from "@/lib/toast";
import { ROUTES } from "@/constants/routes";
import Loader from "@/components/ui/Loader";
import AuthArtPanel from "@/components/features/auth/AuthArtPanel";

// Cobalt layout matching /login and /forgot-password — not the old porcelain
// AuthGateCard. Profile can email this link while signed in, so guest-only
// redirect stays off.
const FIELD =
  "h-[50px] w-full rounded-cn-sm border border-cn-muted bg-white px-4 text-cn-ink transition-colors duration-150 hover:border-cn-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent";
const LABEL = "text-cn-sm font-semibold text-cn-ink";
const PRIMARY_BUTTON =
  "inline-flex h-[52px] w-full items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:opacity-70";

function validateForm(form) {
  const errors = {};
  if (!form.newPassword) {
    errors.newPassword = "New password is required.";
  } else if (form.newPassword.length < 8) {
    errors.newPassword = "Password must be at least 8 characters.";
  }

  if (!form.confirmPassword) {
    errors.confirmPassword = "Please confirm your new password.";
  } else if (form.newPassword && form.newPassword !== form.confirmPassword) {
    errors.confirmPassword = "Passwords do not match.";
  }

  return errors;
}

function AuthShell({ title, subtitle, children }) {
  return (
    <section className="pt-6">
      <div className="cn-container grid min-h-[calc(100svh-var(--cn-nav-h)-48px)] gap-10 grid-cols-[minmax(0,1fr)_minmax(0,1fr)] max-[60rem]:grid-cols-[minmax(0,1fr)]">
        <AuthArtPanel className="min-h-[560px] rounded-cn-lg max-[60rem]:min-h-[280px]" />
        <div className="grid place-items-center py-10">
          <div className="grid w-[min(440px,100%)] gap-6">
            <div>
              <h1 className="text-cn-3xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-ink">
                {title}
              </h1>
              {subtitle && <p className="mt-3 text-cn-ink-2">{subtitle}</p>}
            </div>
            {children}
          </div>
        </div>
      </div>
    </section>
  );
}

export default function ResetPasswordForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { status } = useAuth();
  const uid = searchParams.get("uid");
  const token = searchParams.get("token");

  const [form, setForm] = useState({ newPassword: "", confirmPassword: "" });
  const [errors, setErrors] = useState({});
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);

  if (status === "idle" || status === "loading") {
    return <Loader tone="cobalt" label="Checking Session..." />;
  }

  const handleFieldChange = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
    setErrors((prev) => ({ ...prev, [field]: undefined }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const validationErrors = validateForm(form);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }

    setIsSubmitting(true);
    try {
      const message = await resetPassword({
        uid,
        token,
        newPassword: form.newPassword,
        confirmPassword: form.confirmPassword,
      });
      setIsSuccess(true);
      toastSuccess(message || "Your password has been reset successfully.");
      setTimeout(() => router.push(ROUTES.LOGIN), 1800);
    } catch (error) {
      toastError(
        error?.message || "Unable to reset your password. Please try again.",
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!uid || !token) {
    return (
      <AuthShell
        title="Invalid reset link"
        subtitle="This password reset link is invalid or has expired."
      >
        <p className="text-cn-sm text-cn-muted">
          <Link
            href={ROUTES.FORGOT_PASSWORD}
            className="font-semibold text-cn-accent no-underline hover:underline"
          >
            Request a new reset link
          </Link>
        </p>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      title="Choose a new password"
      subtitle="Enter a new password for your Cool Nerdz account."
    >
      {isSuccess ? (
        <p
          role="status"
          className="flex items-start gap-2.5 rounded-cn-sm border border-cn-rule bg-cn-paper-2 px-4 py-3 text-cn-sm text-cn-ink"
        >
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-cn-accent" />
          <span>
            Your password has been reset successfully. Redirecting to sign
            in…
          </span>
        </p>
      ) : (
        <form onSubmit={handleSubmit} className="grid gap-6">
          <div className="grid gap-1">
            <label htmlFor="input-reset-new-password" className={LABEL}>
              New password
            </label>
            <div className="relative">
              <input
                id="input-reset-new-password"
                type={showNewPassword ? "text" : "password"}
                required
                autoComplete="new-password"
                className={`${FIELD} pr-[72px]`}
                value={form.newPassword}
                onChange={handleFieldChange("newPassword")}
                aria-invalid={Boolean(errors.newPassword)}
              />
              <button
                type="button"
                onClick={() => setShowNewPassword((shown) => !shown)}
                aria-label={showNewPassword ? "Hide password" : "Show password"}
                className="absolute top-1/2 right-1.5 h-[38px] -translate-y-1/2 rounded-cn-sm px-3 text-cn-sm font-semibold text-cn-ink-2 transition-colors duration-150 hover:bg-cn-paper-2"
              >
                {showNewPassword ? "Hide" : "Show"}
              </button>
            </div>
            {errors.newPassword && (
              <p
                role="alert"
                className="flex items-start gap-2 text-cn-sm text-[#b91c1c]"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{errors.newPassword}</span>
              </p>
            )}
          </div>

          <div className="grid gap-1">
            <label htmlFor="input-reset-confirm-password" className={LABEL}>
              Confirm new password
            </label>
            <div className="relative">
              <input
                id="input-reset-confirm-password"
                type={showConfirmPassword ? "text" : "password"}
                required
                autoComplete="new-password"
                className={`${FIELD} pr-[72px]`}
                value={form.confirmPassword}
                onChange={handleFieldChange("confirmPassword")}
                aria-invalid={Boolean(errors.confirmPassword)}
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword((shown) => !shown)}
                aria-label={
                  showConfirmPassword ? "Hide password" : "Show password"
                }
                className="absolute top-1/2 right-1.5 h-[38px] -translate-y-1/2 rounded-cn-sm px-3 text-cn-sm font-semibold text-cn-ink-2 transition-colors duration-150 hover:bg-cn-paper-2"
              >
                {showConfirmPassword ? "Hide" : "Show"}
              </button>
            </div>
            {errors.confirmPassword && (
              <p
                role="alert"
                className="flex items-start gap-2 text-cn-sm text-[#b91c1c]"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{errors.confirmPassword}</span>
              </p>
            )}
          </div>

          <button
            id="submit-reset-password-btn"
            type="submit"
            disabled={isSubmitting}
            className={PRIMARY_BUTTON}
          >
            {isSubmitting ? "Resetting..." : "Reset password"}
            {!isSubmitting && <ArrowRight className="h-[18px] w-[18px]" />}
          </button>
        </form>
      )}

      {!isSuccess && (
        <p className="text-center text-cn-sm text-cn-muted">
          <Link
            href={ROUTES.LOGIN}
            className="font-semibold text-cn-accent no-underline hover:underline"
          >
            Back to sign in
          </Link>
        </p>
      )}
    </AuthShell>
  );
}
