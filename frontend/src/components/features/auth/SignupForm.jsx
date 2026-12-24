"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowRight, Eye, EyeOff } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { useGuestOnlyRoute } from "@/hooks/useGuestOnlyRoute";
import { useNextPath } from "@/hooks/useNextPath";
import { buildAuthUrl } from "@/lib/authRedirect";
import { ROUTES } from "@/constants/routes";
import { getApiErrorMessage, getApiFieldErrors } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import Loader from "@/components/ui/Loader";

// Django `AbstractUser` first/last name cap — same limit the API enforces.
const NAME_MAX_LENGTH = 150;
// Markup / injection markers — never allowed in a name.
const NAME_MARKUP = /[<>{}[\]\\/;=`$"*]/;
// Letters first; after that digits, spaces, hyphen, apostrophe, period OK.
// Digits at the start are rejected ("2Ali" bad, "Ali2" fine).
const NAME_PATTERN = /^[\p{L}][\p{L}\d \-'.]*$/u;

function personNameError(value, fieldLabel) {
  const name = value.trim();
  if (!name) return null;
  if (NAME_MARKUP.test(name)) {
    return `${fieldLabel} can only use letters — no special characters.`;
  }
  if (/^\d/.test(name)) {
    return `${fieldLabel} cannot start with a number.`;
  }
  if (!NAME_PATTERN.test(name)) {
    return `${fieldLabel} can only use letters, and numbers after letters.`;
  }
  return null;
}

const SIGNUP_API_FIELD_MAP = {
  first_name: "firstName",
  last_name: "lastName",
  email: "email",
  password: "password",
  role: "role",
};

// What a visitor may apply as (`users.SignupSerializer.SELF_SIGNUP_CHOICES`).
// ADMIN is deliberately absent here and rejected server-side too.
//
// **ADVISOR is not a backend role.** An advisor has always been a TEACHER-role
// account carrying `is_advisor` everywhere in this codebase, so what this
// third option really selects is *which application the account has to pass*:
// the server creates an `AdvisorOnboarding` instead of a `TeacherOnboarding`,
// and `is_advisor` is granted only when an admin approves it.
//
// **All three answers now open an application**, which is what the heading
// beside this form has always promised: this is a programme people apply to.
// A student gets a `StudentOnboarding` and an admin reads it before they can
// join a course — which is why the student copy below describes an
// application rather than the pathway questionnaire. That questionnaire still
// happens; it runs after approval, because it ends in a purchase.
const SIGNUP_ROLES = {
  STUDENT: "STUDENT",
  TEACHER: "TEACHER",
  ADVISOR: "ADVISOR",
};

const ROLE_OPTIONS = [
  {
    value: SIGNUP_ROLES.STUDENT,
    label: "Student",
    hint: "An athlete, scholar or founder",
  },
  {
    value: SIGNUP_ROLES.TEACHER,
    label: "Teacher",
    hint: "Faculty applying to teach",
  },
  {
    value: SIGNUP_ROLES.ADVISOR,
    label: "Advisor",
    hint: "A professional joining the advisory council",
  },
];

// What the side rail says happens after the account is made, per option. Each
// one is a different journey and the rail is the only place it is described
// before somebody commits to it.
const NEXT_STEPS = {
  [SIGNUP_ROLES.STUDENT]:
    "You'll complete a short application — your school, why you're applying, a parent or guardian if you're under 18, and a quick verification video. An admin reviews it before your courses open.",
  [SIGNUP_ROLES.TEACHER]:
    "You'll land in the teacher portal and complete a short application. An admin reviews it before you can publish a course.",
  [SIGNUP_ROLES.ADVISOR]:
    "You'll complete a short application — where you practice, your licence or resume, a verification video and a safeguarding commitment. An admin reads it before students can book you.",
};

// And what the toast says the moment the account exists.
const WELCOME_NEXT = {
  [SIGNUP_ROLES.STUDENT]: "Let's get your application started.",
  [SIGNUP_ROLES.TEACHER]: "Let's get your teaching application started.",
  [SIGNUP_ROLES.ADVISOR]: "Let's get your advisor application started.",
};

// The three steps the design's side rail lists. Only the first happens on this
// page: creating the account is what this form does, and the goals step is the
// onboarding wizard a new student is sent to the moment they are signed in
// (see `useGuestOnlyRoute`). The rail describes the real journey rather than
// promising two more screens that live here.
const JOURNEY = [
  { title: "Create your account", hint: "Name, email and who you are" },
  { title: "Your application", hint: "A few short steps, then we read it" },
  { title: "Start learning", hint: "Once you're approved" },
];

const FIELD =
  "h-[50px] w-full rounded-cn-sm border border-cn-muted bg-white px-4 text-cn-ink transition-colors duration-150 hover:border-cn-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent";
const LABEL = "text-cn-sm font-semibold text-cn-ink";
// Same required marker the onboarding forms already use (G-002).
const REQUIRED_MARK = (
  <span className="text-cn-p-warn" aria-hidden="true">
    *
  </span>
);
// The eye sits inside the field, so the input needs room on the right for it
// — without this the dots run underneath the button on a long password.
const PASSWORD_FIELD = `${FIELD} pr-12`;

/**
 * A password field with its own show/hide eye.
 *
 * **Each field owns its own toggle**, rather than one switch revealing both.
 * The two are revealed for different reasons — "did I typo the first one" and
 * "did I typo the second one" — and a single control that unmasked a password
 * the person was not looking at is a surprise in the one place on this form
 * where surprises are shoulder-surfed.
 *
 * `type="button"` is load-bearing: a bare `<button>` inside a `<form>`
 * submits it, so without it the eye would create the account.
 *
 * The state resets to hidden on nothing — it is per-field React state and
 * lives only as long as the page, which is the whole of what it should
 * outlive.
 */
// Same rules Django's AUTH_PASSWORD_VALIDATORS enforce on signup — shown up
// front (G-004), matching AcceptInvitation, not only after a failed submit.
const PASSWORD_RULES_HINT =
  "Use at least 8 characters. Avoid common passwords, all numbers, and personal details.";

function PasswordField({
  id,
  label,
  // What the toggle calls this field out loud. Separate from `label`, which
  // is an instruction ("Create a password") and reads as nonsense inside
  // one ("Show create a password"). The two buttons on this form are
  // otherwise identical to a screen reader, which is the thing to avoid.
  fieldName,
  value,
  onChange,
  isVisible,
  onToggleVisible,
  invalid = false,
  error = null,
  hint = null,
}) {
  const hintId = hint ? `${id}-hint` : undefined;
  // Create-password shares a row-level rules hint (`input-signup-password-hint`)
  // so both fields stay inline; wire that for screen readers when no local hint.
  const describedBy =
    hintId ||
    (id === "input-signup-password" ? "input-signup-password-hint" : undefined);
  return (
    <div className="grid gap-1">
      <label htmlFor={id} className={LABEL}>
        {label} {REQUIRED_MARK}
      </label>
      <div className="relative">
        <input
          id={id}
          type={isVisible ? "text" : "password"}
          className={PASSWORD_FIELD}
          required
          minLength={8}
          autoComplete="new-password"
          aria-invalid={invalid ? "true" : undefined}
          aria-describedby={describedBy}
          value={value}
          onChange={onChange}
        />
        <button
          type="button"
          onClick={onToggleVisible}
          // The label says what pressing it will do, which is what a screen
          // reader user needs; `aria-pressed` says which state it is in.
          aria-label={`${isVisible ? "Hide" : "Show"} ${fieldName}`}
          aria-pressed={isVisible}
          aria-controls={id}
          title={isVisible ? "Hide password" : "Show password"}
          className="absolute inset-y-0 right-0 grid w-12 place-items-center rounded-r-cn-sm text-cn-muted transition-colors duration-150 hover:text-cn-accent focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent"
        >
          {isVisible ? (
            <EyeOff className="h-[18px] w-[18px]" />
          ) : (
            <Eye className="h-[18px] w-[18px]" />
          )}
        </button>
      </div>
      {hint && (
        <p id={hintId} className="text-cn-xs text-cn-muted">
          {hint}
        </p>
      )}
      {error && <p className="text-cn-xs text-[#b91c1c]">{error}</p>}
    </div>
  );
}

// This form never shows a username field — the real login is by email, so
// `username` is only an internal, never-shown identifier. Derive one from the
// email's local part with a random suffix so a uniqueness collision (backend
// enforces case-insensitive uniqueness) doesn't surface a confusing "username
// taken" error to someone who never entered one.
function generateUsername(email) {
  const base =
    email
      .split("@")[0]
      ?.toLowerCase()
      .replace(/[^a-z0-9_.-]/g, "") || "user";
  const suffix = Math.random().toString(36).slice(2, 6);
  return `${base}-${suffix}`;
}

// Client-side check for every required field at once. Native HTML `required`
// only ever surfaces the first invalid control per submit (G-001), so the
// form runs with `noValidate` and this collects the full set to render under
// each field — same shape as `ResetPasswordForm.validateForm`.
function validateSignupForm(form) {
  const errors = {};
  if (!form.firstName.trim()) {
    errors.firstName = "First name is required.";
  } else if (form.firstName.trim().length > NAME_MAX_LENGTH) {
    errors.firstName = `First name must be ${NAME_MAX_LENGTH} characters or fewer.`;
  } else {
    const firstNameError = personNameError(form.firstName, "First name");
    if (firstNameError) errors.firstName = firstNameError;
  }
  if (!form.lastName.trim()) {
    errors.lastName = "Last name is required.";
  } else if (form.lastName.trim().length > NAME_MAX_LENGTH) {
    errors.lastName = `Last name must be ${NAME_MAX_LENGTH} characters or fewer.`;
  } else {
    const lastNameError = personNameError(form.lastName, "Last name");
    if (lastNameError) errors.lastName = lastNameError;
  }
  if (!form.email.trim()) {
    errors.email = "Email address is required.";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
    errors.email = "Enter a valid email address.";
  }
  if (!form.password) {
    errors.password = "Password is required.";
  } else if (form.password.length < 8) {
    errors.password = "Password must be at least 8 characters.";
  }
  if (!form.confirmPassword) {
    errors.confirmPassword = "Please confirm your password.";
  } else if (form.password && form.password !== form.confirmPassword) {
    errors.confirmPassword = "Those two passwords don't match.";
  }
  // G-006 — Terms/Privacy consent must be ticked before Create account.
  if (!form.acceptedTerms) {
    errors.acceptedTerms =
      "Tick the box to agree to the Terms and Privacy policy.";
  }
  return errors;
}

export default function SignupForm() {
  const { signup } = useAuth();
  const { shouldBlock, isAuthenticated } = useGuestOnlyRoute();
  const nextPath = useNextPath();
  const [form, setForm] = useState({
    role: SIGNUP_ROLES.STUDENT,
    firstName: "",
    lastName: "",
    email: "",
    password: "",
    confirmPassword: "",
    acceptedTerms: false,
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  // One per field rather than one for both — see `PasswordField`.
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [referralCode, setReferralCode] = useState("");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get("ref");
    if (code) setReferralCode(code.trim().toUpperCase());

    // `?role=` preselects one of the three. It is what `/join-our-team`
    // links with, so somebody who has just read a page about advising is not
    // asked to find "Advisor" again on this one.
    //
    // Read after mount with `window.location.search` rather than through
    // `useSearchParams`, the rule `useNextPath` documents: this page is
    // statically rendered, and the hook would demand a Suspense boundary
    // around it and make the server and client markup differ.
    //
    // Checked against `SIGNUP_ROLES` rather than trusted: the value lands in
    // a radio group and travels to the API, and anybody can type a URL. An
    // unknown one is ignored, which leaves the default — never an empty
    // selection somebody has to notice.
    const role = params.get("role")?.trim().toUpperCase();
    if (role && Object.hasOwn(SIGNUP_ROLES, role)) {
      setForm((prev) => ({ ...prev, role: SIGNUP_ROLES[role] }));
    }
  }, []);

  if (shouldBlock && !isSubmitting) {
    return (
      <Loader
        // This page is on the cobalt system, and so is the screen a signed-in
        // visitor is on their way to — without the tone the hand-off flashes a
        // cream page and a pine spinner under a cobalt navbar.
        tone="cobalt"
        label={isAuthenticated ? "Redirecting..." : "Checking Session..."}
      />
    );
  }

  function updateField(field) {
    return (event) => {
      if (event.target.type === "checkbox") {
        const checked = event.target.checked;
        setForm((prev) => ({ ...prev, [field]: checked }));
        setFieldErrors((prev) =>
          prev[field] ? { ...prev, [field]: undefined } : prev,
        );
        return;
      }

      let value = event.target.value;

      // Name fields: must start with a letter; digits after letters are fine.
      // Leading digits / markup show an error immediately (and markup is stripped).
      if (field === "firstName" || field === "lastName") {
        const label = field === "firstName" ? "First name" : "Last name";
        if (NAME_MARKUP.test(value)) {
          value = value.replace(NAME_MARKUP, "");
        }
        setForm((prev) => ({ ...prev, [field]: value }));
        const liveError = personNameError(value, label);
        setFieldErrors((prev) => ({
          ...prev,
          [field]: liveError || undefined,
        }));
        return;
      }

      setForm((prev) => ({ ...prev, [field]: value }));
      setFieldErrors((prev) =>
        prev[field] ? { ...prev, [field]: undefined } : prev,
      );
    };
  }

  // Navigation itself is NOT done here — useGuestOnlyRoute (above) reacts to
  // isAuthenticated flipping true and routes by role: a new student goes to
  // /onboarding and a new teacher or advisor straight to their portal. Doing
  // it here too would race that check.
  //
  // Whichever of those they land on, the matching onboarding gate takes the
  // screen and hands them their application — `StudentOnboardingGate` sits on
  // both /onboarding and the student portal for exactly that reason, so a new
  // student reaches their application by either route rather than the
  // pathway questionnaire they cannot finish yet.
  //
  // **Creating the account is the last thing that happens on this screen.**
  // It used to hand over to a "check your email" panel instead, and nothing
  // moved until a link was opened — which meant somebody who applied on a
  // laptop and read their mail on a phone confirmed in one browser and was
  // asked to sign in again in the other, and anybody whose mail was slow or
  // filtered got no further at all. The link is still sent and still has to
  // be opened before the application can be *submitted*; it is simply no
  // longer in the way of starting one.
  async function handleSubmit(event) {
    event.preventDefault();

    const validationErrors = validateSignupForm(form);
    if (Object.keys(validationErrors).length > 0) {
      setFieldErrors(validationErrors);
      setFormError("");
      return;
    }

    setFieldErrors({});
    setFormError("");
    setIsSubmitting(true);
    try {
      const { user, email, emailVerificationSent, emailVerificationRequired } =
        await signup({
          username: generateUsername(form.email.trim()),
          firstName: form.firstName.trim(),
          lastName: form.lastName.trim(),
          email: form.email.trim(),
          password: form.password,
          role: form.role,
          referralCode: referralCode || undefined,
        });

      // The welcome, and then the one thing still waiting in their inbox.
      // `useGuestOnlyRoute` is already taking them to their application, so
      // both of these are read on the screen they land on rather than here —
      // which is why the second carries a longer life than a toast's default.
      toastSuccess(
        `Welcome, ${user.name || user.email}. ${WELCOME_NEXT[form.role] ?? WELCOME_NEXT[SIGNUP_ROLES.STUDENT]}`,
      );

      // Only ever claimed when the server says the mail actually left: a
      // mailer that is down would otherwise produce a cheerful "check your
      // inbox" over nothing. `null` means the send had not finished when the
      // response was built, so nothing is said rather than something
      // unfounded — the review step at the end of the application offers a
      // fresh link either way, and so does Profile & settings.
      if (emailVerificationSent === true) {
        toastSuccess(
          `Check your email — we've sent a confirmation link to ${email}.${
            emailVerificationRequired
              ? " Open it before you send your application."
              : ""
          }`,
          { duration: 10000 },
        );
      } else if (emailVerificationSent === false) {
        toastError(
          "We couldn't send your confirmation email just now. You can ask for another one from Profile & settings.",
          { duration: 10000 },
        );
      }
    } catch (error) {
      // Field-level API errors (e.g. first_name max 150) must sit under the
      // matching input — not in the banner below the password row (G-003).
      const apiFieldErrors = getApiFieldErrors(error, SIGNUP_API_FIELD_MAP);
      if (Object.keys(apiFieldErrors).length > 0) {
        setFieldErrors(apiFieldErrors);
        setFormError("");
        toastError(
          Object.values(apiFieldErrors)[0] ||
            "Unable to create your account. Please try again.",
        );
      } else {
        const message = getApiErrorMessage(
          error,
          "Unable to create your account. Please try again.",
        );
        setFormError(message);
        toastError(message);
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  // Only once there is something to compare against, and only once they have
  // diverged — a half-typed confirmation is not a mismatch.
  const mismatched =
    form.confirmPassword.length > 0 && form.password !== form.confirmPassword;

  return (
    <section className="py-16">
      <div className="cn-container grid items-stretch gap-6 lg:grid-cols-[minmax(0,4fr)_minmax(0,8fr)]">
        {/* The design's cobalt side rail: where you are, and what follows. */}
        <aside className="relative grid content-start gap-6 overflow-hidden rounded-cn-lg bg-cn-accent p-10 text-cn-on-ink">
          <img
            src="/images/design/mark-white.png"
            alt=""
            aria-hidden="true"
            width={220}
            height={269}
            className="pointer-events-none absolute -right-10 -bottom-12 w-[220px] opacity-[0.14]"
          />
          <Link
            href={ROUTES.HOME}
            className="relative inline-flex text-cn-sm font-semibold text-cn-on-ink-2 no-underline hover:underline"
          >
            Cool Nerdz
          </Link>
          <h1 className="relative text-cn-3xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-on-ink">
            Apply to Cool Nerdz.
          </h1>
          <p className="relative text-cn-on-ink-2">
            Create your account, tell us what you want to work on, and start
            your first course.
          </p>

          <ol className="relative m-0 grid list-none gap-2 p-0">
            {JOURNEY.map((step, index) => {
              const isCurrent = index === 0;
              return (
                <li
                  key={step.title}
                  aria-current={isCurrent ? "step" : undefined}
                  className={`flex items-center gap-4 rounded-cn-sm p-3 transition-[background-color,opacity] duration-200 ${
                    isCurrent ? "bg-white/12 opacity-100" : "opacity-65"
                  }`}
                >
                  <span
                    className={`grid h-9 w-9 flex-none place-items-center rounded-full font-bold ${
                      isCurrent
                        ? "border-[1.5px] border-white bg-white text-cn-accent-3"
                        : "border-[1.5px] border-white/50"
                    }`}
                  >
                    {index + 1}
                  </span>
                  <span>
                    <b className="block">{step.title}</b>
                    <small className="text-cn-xs text-cn-on-ink-2">
                      {step.hint}
                    </small>
                  </span>
                </li>
              );
            })}
          </ol>

          <div className="relative grid gap-2 border-t border-white/20 pt-6 text-cn-sm">
            <b>What happens next</b>
            <p className="text-cn-on-ink-2">
              {NEXT_STEPS[form.role] ?? NEXT_STEPS[SIGNUP_ROLES.STUDENT]}
            </p>
          </div>
        </aside>

        <form
          noValidate
          onSubmit={handleSubmit}
          className="grid gap-6 rounded-cn-lg border border-cn-rule bg-white p-10 shadow-cn-2"
        >
          <div className="grid gap-2 text-cn-sm font-semibold text-cn-accent">
            <span>Step 1 of 3</span>
            <div className="h-1.5 overflow-hidden rounded-full bg-cn-paper-3">
              <i className="block h-full w-1/3 rounded-[inherit] bg-cn-accent transition-[width] duration-[400ms] ease-cn-out" />
            </div>
          </div>

          <div>
            <h2 className="text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-ink">
              Tell us about you.
            </h2>
            <p className="mt-2 text-cn-ink-2">
              This becomes your portal account.
            </p>
          </div>

          <fieldset className="m-0 grid min-w-0 gap-1 border-0 p-0">
            <legend className="mb-1 text-cn-sm font-semibold text-cn-ink">
              I&apos;m applying as {REQUIRED_MARK}
            </legend>
            <div className="grid gap-3 sm:grid-cols-3">
              {ROLE_OPTIONS.map((option) => {
                const isChecked = form.role === option.value;
                return (
                  <label key={option.value} className="cursor-pointer">
                    <input
                      type="radio"
                      name="signup-role"
                      value={option.value}
                      checked={isChecked}
                      onChange={updateField("role")}
                      className="sr-only"
                    />
                    <span
                      className={`grid h-full gap-0.5 rounded-cn border-[1.5px] p-4 transition-[border-color,background-color] duration-150 ${
                        isChecked
                          ? "border-cn-accent bg-cn-paper-3"
                          : "border-cn-rule"
                      }`}
                    >
                      <b>{option.label}</b>
                      <small className="text-cn-xs text-cn-muted">
                        {option.hint}
                      </small>
                    </span>
                  </label>
                );
              })}
            </div>
            {/* Faculty only: a student has the whole public site to read
                before applying, while what a teacher or an advisor is
                actually signing up to — the two jobs, the evidence each
                application asks for, and a form they can send instead — is
                all on one page they have no other way of finding from here. */}
            {form.role !== SIGNUP_ROLES.STUDENT && (
              <p className="mt-2 text-cn-xs text-cn-muted">
                Not sure yet?{" "}
                <Link
                  href={ROUTES.JOIN_TEAM}
                  className="font-semibold text-cn-accent underline underline-offset-4"
                >
                  Read about joining the Cool Nerd Teachers
                </Link>{" "}
                — you can ask us a question there without creating an account.
              </p>
            )}
          </fieldset>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="grid gap-1">
              <label htmlFor="input-signup-first" className={LABEL}>
                First name {REQUIRED_MARK}
              </label>
              <input
                id="input-signup-first"
                className={FIELD}
                required
                maxLength={NAME_MAX_LENGTH}
                autoComplete="given-name"
                aria-invalid={fieldErrors.firstName ? "true" : undefined}
                value={form.firstName}
                onChange={updateField("firstName")}
              />
              {fieldErrors.firstName && (
                <p className="text-cn-xs text-[#b91c1c]">
                  {fieldErrors.firstName}
                </p>
              )}
            </div>
            <div className="grid gap-1">
              <label htmlFor="input-signup-last" className={LABEL}>
                Last name {REQUIRED_MARK}
              </label>
              <input
                id="input-signup-last"
                className={FIELD}
                required
                maxLength={NAME_MAX_LENGTH}
                autoComplete="family-name"
                aria-invalid={fieldErrors.lastName ? "true" : undefined}
                value={form.lastName}
                onChange={updateField("lastName")}
              />
              {fieldErrors.lastName && (
                <p className="text-cn-xs text-[#b91c1c]">
                  {fieldErrors.lastName}
                </p>
              )}
            </div>
          </div>

          <div className="grid gap-1">
            <label htmlFor="input-signup-email" className={LABEL}>
              Email address {REQUIRED_MARK}
            </label>
            <input
              id="input-signup-email"
              type="email"
              className={FIELD}
              required
              autoComplete="email"
              placeholder="you@example.com"
              aria-invalid={fieldErrors.email ? "true" : undefined}
              value={form.email}
              onChange={updateField("email")}
            />
            {fieldErrors.email && (
              <p className="text-cn-xs text-[#b91c1c]">{fieldErrors.email}</p>
            )}
          </div>

          {/* Rules sit under the whole row, not inside the first cell — a
              hint in one column was stretching that cell and throwing the
              confirm field out of horizontal line with Create a password. */}
          <div className="grid gap-1">
            <div className="grid items-start gap-4 sm:grid-cols-2">
              <PasswordField
                id="input-signup-password"
                label="Create a password"
                fieldName="password"
                value={form.password}
                onChange={updateField("password")}
                isVisible={showPassword}
                onToggleVisible={() => setShowPassword((shown) => !shown)}
                invalid={Boolean(fieldErrors.password)}
                error={fieldErrors.password || null}
                hint={null}
              />
              <PasswordField
                id="input-signup-password-confirm"
                label="Confirm your password"
                fieldName="password confirmation"
                value={form.confirmPassword}
                onChange={updateField("confirmPassword")}
                isVisible={showConfirmPassword}
                onToggleVisible={() =>
                  setShowConfirmPassword((shown) => !shown)
                }
                // Live mismatch once both sides have text; submit also collects
                // empty/mismatch via `validateSignupForm` so empty forms show
                // every field error together (G-001).
                invalid={mismatched || Boolean(fieldErrors.confirmPassword)}
                error={
                  fieldErrors.confirmPassword ||
                  (mismatched ? "Those two passwords don't match." : null)
                }
              />
            </div>
            <p
              id="input-signup-password-hint"
              className="text-cn-xs text-cn-muted"
            >
              {PASSWORD_RULES_HINT}
            </p>
          </div>

          {/* G-006 — required Terms / Privacy consent before Create account.
              Labels match the footer legal nav (Terms of Compliance /
              Privacy Covenants). */}
          <div className="grid gap-1">
            <label className="flex cursor-pointer items-start gap-3 text-cn-sm leading-relaxed text-cn-ink">
              <input
                id="input-signup-terms"
                type="checkbox"
                checked={Boolean(form.acceptedTerms)}
                onChange={updateField("acceptedTerms")}
                required
                aria-invalid={fieldErrors.acceptedTerms ? "true" : undefined}
                className="mt-0.5 h-4 w-4 shrink-0 accent-cn-accent"
              />
              <span>
                I agree to the{" "}
                <Link
                  href={ROUTES.TERMS}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-semibold text-cn-accent no-underline hover:underline"
                >
                  Terms of Compliance
                </Link>{" "}
                and{" "}
                <Link
                  href={ROUTES.PRIVACY}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-semibold text-cn-accent no-underline hover:underline"
                >
                  Privacy Covenants
                </Link>{" "}
                {REQUIRED_MARK}
              </span>
            </label>
            {fieldErrors.acceptedTerms && (
              <p className="text-cn-xs text-[#b91c1c]">
                {fieldErrors.acceptedTerms}
              </p>
            )}
          </div>

          {formError && (
            <p
              role="alert"
              className="flex items-start gap-2.5 rounded-cn-sm bg-[#fdecec] px-4 py-3 text-cn-sm text-[#b91c1c]"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{formError}</span>
            </p>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-cn-rule pt-6">
            <p className="text-cn-sm text-cn-muted">
              Already have an account?{" "}
              <Link
                href={buildAuthUrl(ROUTES.LOGIN, nextPath)}
                className="font-semibold text-cn-accent no-underline hover:underline"
              >
                Log in
              </Link>
            </p>
            <button
              id="submit-signup-btn"
              type="submit"
              disabled={isSubmitting}
              className="ml-auto inline-flex h-[52px] items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:opacity-70"
            >
              {isSubmitting ? "Creating your account..." : "Create account"}
              {!isSubmitting && <ArrowRight className="h-[18px] w-[18px]" />}
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
