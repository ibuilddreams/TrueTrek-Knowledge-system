"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  BadgeCheck,
  KeyRound,
  Loader2,
  LogOut,
  MailWarning,
  Upload,
} from "lucide-react";
import { getProfile, updateProfile } from "@/services/profileService";
import {
  forgotPassword,
  resendVerificationEmail,
} from "@/services/authService";
import { toastError, toastSuccess } from "@/lib/toast";
import { getInitials } from "@/lib/initials";
import {
  isPartialUsPhoneNumber,
  toStoredPhoneNumber,
} from "@/lib/phone";
import { useAuth } from "@/hooks/useAuth";
import { useLogoutFlow } from "@/hooks/useLogoutFlow";
import Loader from "@/components/ui/Loader";
import ConfirmDialog from "@/components/ui/ConfirmDialog";
import PhoneNumberField from "@/components/ui/PhoneNumberField";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import {
  PortalButton,
  PortalPageHead,
  PortalPill,
} from "@/components/features/portal/shell/PortalUI";
import {
  ERROR_CLASS,
  FIELD_CLASS,
  HINT_CLASS,
  LABEL_CLASS,
} from "@/components/features/teachers/onboarding/fieldStyles";
import AvatarCropModal from "./AvatarCropModal";

/** Same floor as student onboarding — the calendar must not open before this. */
const MIN_DOB = "1900-01-01";

function todayIsoDate() {
  return new Date().toISOString().slice(0, 10);
}

/**
 * The design's `profilePage(role)` — the account card on the left, the forms
 * on the right (`.g12`), rendered inside the portal shell for all three roles.
 *
 * Two of the design's cards are deliberately not built. Its "Gender" select
 * has no field behind it (`users.UserProfile` carries avatar, bio, date of
 * birth, phone, address, city, country and website, and nothing else), and its
 * "Notifications" card has no preferences endpoint at all — three checkboxes
 * that save nowhere are worse than no checkboxes. Its "Password" card is kept,
 * because the mechanism this app really has for a signed-in user is the
 * emailed reset link — the same `/auth/forgot-password/` path as guest Forgot
 * Password — so the card sends that mail in place and toasts, rather than
 * routing to a guest-only page that would bounce them back to the portal.
 *
 * One card the design does not have is added: signing out. The account menu
 * at the foot of the rail is the only other way out of a portal, and it is a
 * popover somebody has to know is there — while "Profile & settings" is the
 * screen people actually open looking for it. It signs out through
 * `useLogoutFlow`, the same path the account menu and the site header use, so
 * there is one teardown rather than three: the session is cleared, the
 * full-screen overlay shows, and it lands on /login.
 */
const EMPTY_FORM = {
  fullName: "",
  email: "",
  phone: "",
  dob: "",
};

function mapProfileToForm(profile) {
  return {
    fullName: profile?.full_name || "",
    email: profile?.email || "",
    // Normalize legacy free-text phones into the +1 national shape the field
    // stores, so "00000000000" becomes a typed US number rather than raw digits.
    phone: toStoredPhoneNumber(profile?.profile?.phone_number || ""),
    dob: profile?.profile?.date_of_birth || "",
  };
}

function validateForm(form) {
  const errors = {};
  if (!form.fullName.trim()) {
    errors.fullName = "Full name is required.";
  }
  if (!form.email.trim()) {
    errors.email = "Email address is required.";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
    errors.email = "Enter a valid email address.";
  }
  // Blank is fine; half-typed is not — same rule as onboarding / checkout.
  if (isPartialUsPhoneNumber(form.phone)) {
    errors.phone =
      "That number isn't finished — a US number is ten digits after the +1.";
  }
  if (form.dob) {
    if (form.dob < MIN_DOB) {
      errors.dob = "Date of birth cannot be before 1900.";
    } else if (form.dob > todayIsoDate()) {
      errors.dob = "That date is in the future.";
    }
  }
  return errors;
}

export default function ProfileForm() {
  const { updateUserName } = useAuth();
  const { isSigningOut, signOut } = useLogoutFlow();
  const [resendMessage, setResendMessage] = useState("");
  const fileInputRef = useRef(null);

  const [form, setForm] = useState(EMPTY_FORM);
  const [initialForm, setInitialForm] = useState(EMPTY_FORM);
  const [errors, setErrors] = useState({});
  const [avatarPreview, setAvatarPreview] = useState(null);
  const [initialAvatarPreview, setInitialAvatarPreview] = useState(null);
  const [avatarFile, setAvatarFile] = useState(null);
  const [roleLabel, setRoleLabel] = useState("");
  const [username, setUsername] = useState("");
  // Read live from the profile rather than from the session cookie the sign-in
  // wrote: that cookie is a snapshot, so somebody who confirmed their address
  // ten seconds ago would go on being told they hadn't until they signed in
  // again.
  const [isEmailVerified, setIsEmailVerified] = useState(true);
  const [isResendingVerification, setIsResendingVerification] = useState(false);
  const [isSendingResetLink, setIsSendingResetLink] = useState(false);
  const [resetLinkMessage, setResetLinkMessage] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [cropSource, setCropSource] = useState(null);
  const [isDiscardDialogOpen, setIsDiscardDialogOpen] = useState(false);

  const hasUnsavedChanges = useMemo(() => {
    return (
      JSON.stringify(form) !== JSON.stringify(initialForm) ||
      avatarPreview !== initialAvatarPreview
    );
  }, [form, initialForm, avatarPreview, initialAvatarPreview]);

  useEffect(() => {
    let isMounted = true;

    (async () => {
      try {
        const response = await getProfile();
        if (!isMounted) return;
        const profile = response?.data;
        const mapped = mapProfileToForm(profile);
        setForm(mapped);
        setInitialForm(mapped);
        setAvatarPreview(profile?.profile?.avatar || null);
        setInitialAvatarPreview(profile?.profile?.avatar || null);
        setRoleLabel(profile?.role || "");
        setUsername(profile?.username || "");
        // Defaults to verified so the prompt can only ever appear on an
        // answer we actually hold — a failed load must not accuse somebody of
        // not confirming an address they confirmed months ago.
        setIsEmailVerified(profile?.is_verified !== false);
      } catch (error) {
        if (!isMounted) return;
        toastError(error?.message || "Unable to load your profile.");
      } finally {
        if (isMounted) setIsLoading(false);
      }
    })();

    return () => {
      isMounted = false;
    };
  }, []);

  const handleFieldChange = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
    setErrors((prev) => ({ ...prev, [field]: undefined }));
  };

  const handleAvatarChange = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setCropSource(URL.createObjectURL(file));
  };

  const closeCropModal = () => {
    setCropSource(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleCropSave = ({ blob, url }) => {
    setAvatarPreview(url);
    setAvatarFile(blob);
    closeCropModal();
  };

  // The portal's rail is always on screen now, so there is nothing to
  // navigate "back" to — discarding puts the form back as it was loaded and
  // leaves the reader where they are.
  const handleDiscardChanges = () => {
    setForm(initialForm);
    setErrors({});
    setAvatarPreview(initialAvatarPreview);
    setAvatarFile(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
    setIsDiscardDialogOpen(false);
  };

  const handleResendVerification = async () => {
    setIsResendingVerification(true);
    setResendMessage("");
    try {
      const result = await resendVerificationEmail();
      // `sent: false` means the server found the address already confirmed —
      // somebody who opened the link in another tab while this one was open.
      // Reflect that rather than promising mail nobody sent.
      if (!result.sent) setIsEmailVerified(true);
      setResendMessage(result.message || "");
      toastSuccess(result.message || "We've sent you a new confirmation link.");
    } catch (error) {
      toastError(error?.message || "Unable to send a new link. Please try again.");
    } finally {
      setIsResendingVerification(false);
    }
  };

  const handleEmailResetLink = async () => {
    const email = form.email.trim();
    if (!email) {
      toastError("Add an email address to your profile before requesting a reset link.");
      return;
    }
    setIsSendingResetLink(true);
    setResetLinkMessage("");
    try {
      // Same endpoint as the guest Forgot Password form — mail carries the
      // uid/token link into Reset Password (new + confirm).
      const message = await forgotPassword({ email });
      const nextMessage =
        message ||
        `A password reset link has been sent to ${email}. Open it to choose a new password.`;
      setResetLinkMessage(nextMessage);
      toastSuccess(nextMessage);
    } catch (error) {
      toastError(
        error?.message || "Unable to send the reset link. Please try again.",
      );
    } finally {
      setIsSendingResetLink(false);
    }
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
      const formData = new FormData();
      formData.append("full_name", form.fullName.trim());
      formData.append("email", form.email.trim());
      formData.append("phone_number", form.phone.trim());
      formData.append("date_of_birth", form.dob || "");
      if (avatarFile) formData.append("avatar", avatarFile, "avatar.jpg");

      const response = await updateProfile(formData);
      const profile = response?.data;
      const mapped = profile ? mapProfileToForm(profile) : form;
      const nextAvatarPreview = profile?.profile?.avatar ?? avatarPreview;
      setForm(mapped);
      setInitialForm(mapped);
      setAvatarPreview(nextAvatarPreview);
      setInitialAvatarPreview(nextAvatarPreview);
      setAvatarFile(null);
      setRoleLabel(profile?.role || roleLabel);
      if (profile) setIsEmailVerified(profile.is_verified !== false);
      updateUserName(mapped.fullName);
      toastSuccess("Profile updated successfully.");
    } catch (error) {
      toastError(error?.message || "Unable to update your profile.");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return (
      <PortalCard className="grid min-h-[320px] place-items-center">
        <Loader fullScreen={false} tone="cobalt" label="Loading your profile..." />
      </PortalCard>
    );
  }

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Profile & settings"
        subtitle="Your account details and how Cool Nerdz contacts you."
      />

      {/* The design's `.g12` — a 1fr account card beside a 2fr column of
          forms, collapsing to one column on a narrow screen. */}
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
        <PortalCard className="flex flex-col items-center gap-3 p-6 text-center">
          <span className="grid h-[88px] w-[88px] flex-none place-items-center overflow-hidden rounded-full bg-cn-p-soft text-[28px] font-bold text-cn-p-soft-ink">
            {avatarPreview ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={avatarPreview}
                alt=""
                className="h-full w-full object-cover"
              />
            ) : (
              getInitials(form.fullName)
            )}
          </span>

          <b className="w-full truncate text-lg text-cn-p-ink">
            {form.fullName || "Your name"}
          </b>
          <span className="w-full truncate text-sm text-cn-p-ink-2">
            {form.email}
          </span>
          {roleLabel && <PortalPill tone="blue">{roleLabel}</PortalPill>}

          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            onChange={handleAvatarChange}
            className="hidden"
          />
          <PortalButton
            variant="sec"
            size="sm"
            onClick={() => fileInputRef.current?.click()}
          >
            <Upload aria-hidden="true" className="h-4 w-4" />
            Change photo
          </PortalButton>
        </PortalCard>

        <div className="flex flex-col gap-5">
          <PortalCard className="p-6">
            <form onSubmit={handleSubmit} className="flex flex-col gap-4">
              <h3 className="text-lg font-bold text-cn-p-ink">Basic information</h3>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label htmlFor="input-profile-username" className={LABEL_CLASS}>
                    Username
                  </label>
                  <input
                    id="input-profile-username"
                    type="text"
                    value={username}
                    readOnly
                    tabIndex={-1}
                    className={`${FIELD_CLASS} cursor-not-allowed bg-cn-p-page text-cn-p-ink-2`}
                  />
                  <p className={HINT_CLASS}>Username cannot be changed.</p>
                </div>

                <div>
                  <label htmlFor="input-profile-full-name" className={LABEL_CLASS}>
                    Full name <span className="text-cn-p-warn">*</span>
                  </label>
                  <input
                    id="input-profile-full-name"
                    type="text"
                    autoComplete="name"
                    value={form.fullName}
                    onChange={handleFieldChange("fullName")}
                    className={FIELD_CLASS}
                  />
                  {errors.fullName && <p className={ERROR_CLASS}>{errors.fullName}</p>}
                </div>

                <div>
                  <label htmlFor="input-profile-email" className={LABEL_CLASS}>
                    Email address <span className="text-cn-p-warn">*</span>
                  </label>
                  <input
                    id="input-profile-email"
                    type="email"
                    autoComplete="email"
                    value={form.email}
                    onChange={handleFieldChange("email")}
                    className={FIELD_CLASS}
                  />
                  {errors.email && <p className={ERROR_CLASS}>{errors.email}</p>}
                </div>

                <PhoneNumberField
                  id="input-profile-phone"
                  label="Phone number"
                  value={form.phone}
                  onChange={(phone) => {
                    setForm((prev) => ({ ...prev, phone }));
                    setErrors((prev) => ({ ...prev, phone: undefined }));
                  }}
                  error={errors.phone}
                  showPrefix={false}
                  placeholder="+1 404-555-0137"
                  hint="US number — ten digits after +1."
                  fieldClassName={FIELD_CLASS}
                  labelClassName={LABEL_CLASS}
                  errorClassName={ERROR_CLASS}
                  hintClassName={HINT_CLASS}
                />

                <div>
                  <label htmlFor="input-profile-dob" className={LABEL_CLASS}>
                    Date of birth
                  </label>
                  <input
                    id="input-profile-dob"
                    type="date"
                    min={MIN_DOB}
                    max={todayIsoDate()}
                    value={form.dob}
                    onChange={handleFieldChange("dob")}
                    className={FIELD_CLASS}
                  />
                  {errors.dob && <p className={ERROR_CLASS}>{errors.dob}</p>}
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-end gap-3">
                {hasUnsavedChanges && (
                  <PortalButton
                    variant="sec"
                    onClick={() => setIsDiscardDialogOpen(true)}
                    disabled={isSubmitting}
                  >
                    Discard changes
                  </PortalButton>
                )}
                <button
                  type="submit"
                  disabled={isSubmitting}
                  aria-busy={isSubmitting}
                  className="inline-flex h-11 items-center justify-center gap-2 rounded-cn-p-sm bg-cn-p-accent px-[18px] text-sm font-semibold whitespace-nowrap text-white transition-colors duration-150 hover:bg-cn-p-accent-hover active:translate-y-px disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {isSubmitting && (
                    <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                  )}
                  {isSubmitting ? "Saving..." : "Save changes"}
                </button>
              </div>
            </form>
          </PortalCard>

          {/* Where somebody actually goes looking for this, and the only
              place the app can offer a fresh link: the resend endpoint mails
              the caller's own address and takes no input, which is what keeps
              it from being an enumeration oracle.

              Shown to everybody, confirmed or not — "Confirmed" over the
              address every message goes to is worth as much as the prompt
              is, and an account that came in by invitation or through Google
              arrives already confirmed. */}
          <PortalCard className="flex flex-col gap-3 p-6">
            <div className="flex flex-wrap items-center gap-3">
              <h3 className="text-lg font-bold text-cn-p-ink">Email address</h3>
              {isEmailVerified ? (
                <span className="inline-flex items-center gap-1.5 rounded-full border border-cn-p-accent-soft bg-cn-p-ok-bg px-3 py-1 text-xs font-semibold text-cn-p-accent">
                  <BadgeCheck className="h-3.5 w-3.5" />
                  Confirmed
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 rounded-full border border-cn-p-warn-bg bg-cn-p-bad-bg px-3 py-1 text-xs font-semibold text-cn-p-warn">
                  <MailWarning className="h-3.5 w-3.5" />
                  Not confirmed
                </span>
              )}
            </div>
            <p className="max-w-[70ch] text-sm text-cn-p-ink-2">
              {isEmailVerified ? (
                <>
                  Everything we send you goes to{" "}
                  <span className="font-semibold text-cn-p-ink">
                    {form.email || "your address"}
                  </span>
                  , and you have confirmed it is yours.
                </>
              ) : (
                <>
                  We sent a confirmation link to{" "}
                  <span className="font-semibold text-cn-p-ink">
                    {form.email || "your address"}
                  </span>{" "}
                  when you signed up. Opening it is how we know we can reach
                  you — this is where any decision on your application, and
                  everything else we send, goes.
                </>
              )}
            </p>
            {resendMessage && !isEmailVerified && (
              <p className="text-sm font-light text-cn-p-ink-2">{resendMessage}</p>
            )}
            {!isEmailVerified && (
              <div className="flex justify-end">
                <PortalButton
                  onClick={handleResendVerification}
                  disabled={isResendingVerification}
                >
                  {isResendingVerification ? (
                    <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                  ) : (
                    <MailWarning aria-hidden="true" className="h-4 w-4" />
                  )}
                  {isResendingVerification ? "Sending..." : "Send me a new link"}
                </PortalButton>
              </div>
            )}
          </PortalCard>

          <PortalCard className="flex flex-col gap-3 p-6">
            <h3 className="text-lg font-bold text-cn-p-ink">Password</h3>
            <p className="max-w-[70ch] text-sm text-cn-p-ink-2">
              Your password is changed through a link emailed to{" "}
              <span className="font-semibold text-cn-p-ink">
                {form.email || "your address"}
              </span>
              , so nobody using your computer can change it without opening your
              inbox.
            </p>
            {resetLinkMessage && (
              <p className="text-sm font-light text-cn-p-ink-2">{resetLinkMessage}</p>
            )}
            <div className="flex justify-end">
              <PortalButton
                variant="sec"
                onClick={handleEmailResetLink}
                disabled={isSendingResetLink || !form.email.trim()}
              >
                {isSendingResetLink ? (
                  <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
                ) : (
                  <KeyRound aria-hidden="true" className="h-4 w-4" />
                )}
                {isSendingResetLink ? "Sending..." : "Email me a reset link"}
              </PortalButton>
            </div>
          </PortalCard>

          <PortalCard className="flex flex-col gap-3 p-6">
            <h3 className="text-lg font-bold text-cn-p-ink">Sign out</h3>
            <p className="max-w-[70ch] text-sm text-cn-p-ink-2">
              Ends this session on this device. Your work is saved as you go,
              so nothing is lost — sign back in with{" "}
              <span className="font-semibold text-cn-p-ink">
                {form.email || "your address"}
              </span>{" "}
              whenever you like.
            </p>
            <div className="flex justify-end">
              <PortalButton
                variant="sec"
                onClick={signOut}
                disabled={isSigningOut}
              >
                <LogOut aria-hidden="true" className="h-4 w-4" />
                {isSigningOut ? "Signing out..." : "Sign out"}
              </PortalButton>
            </div>
          </PortalCard>
        </div>
      </div>

      <AvatarCropModal
        isOpen={Boolean(cropSource)}
        imageSrc={cropSource}
        onCancel={closeCropModal}
        onSave={handleCropSave}
      />

      <ConfirmDialog
        isOpen={isDiscardDialogOpen}
        onClose={() => setIsDiscardDialogOpen(false)}
        onConfirm={handleDiscardChanges}
        title="Discard unsaved changes?"
        message="The details you have edited will go back to what they were when this page loaded."
        confirmLabel="Discard changes"
      />
    </div>
  );
}
