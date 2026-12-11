"use client";

import { useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowRight, Eye, EyeOff } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { useGuestOnlyRoute } from "@/hooks/useGuestOnlyRoute";
import { useNextPath } from "@/hooks/useNextPath";
import { buildAuthUrl } from "@/lib/authRedirect";
import { ROUTES } from "@/constants/routes";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";
import Loader from "@/components/ui/Loader";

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
    "You'll complete a short application — your school, why you're applying, a parent or guardian if you're under 18, and a quick verification video. A real person reads it before your courses open.",
  [SIGNUP_ROLES.TEACHER]:
    "You'll land in the teacher portal and complete a short application. An admin reviews it before you can publish a course.",
  [SIGNUP_ROLES.ADVISOR]:
    "You'll complete a short application — where you practise, your licence or resume, a verification video and a safeguarding commitment. An admin reads it before students can book you.",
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
}) {
  return (
    <div className="grid gap-1">
      <label htmlFor={id} className={LABEL}>
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          type={isVisible ? "text" : "password"}
          className={PASSWORD_FIELD}
          required
          autoComplete="new-password"
          aria-invalid={invalid ? "true" : undefined}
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
    email.split("@")[0]?.toLowerCase().replace(/[^a-z0-9_.-]/g, "") || "user";
  const suffix = Math.random().toString(36).slice(2, 6);
  return `${base}-${suffix}`;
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
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  // One per field rather than one for both — see `PasswordField`.
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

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
      setForm((prev) => ({ ...prev, [field]: event.target.value }));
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

    // Checked here and nowhere else, deliberately. A confirmation field is a
    // typo guard rather than a security control — the server never sees it
    // and has nothing to compare it against — and the typo it guards against
    // is the expensive one on this form: a password nobody can reproduce, on
    // an account that then needs a reset email to recover, before the
    // applicant has even started their application.
    if (form.password !== form.confirmPassword) {
      const message = "Those two passwords don't match.";
      setFormError(message);
      toastError(message);
      return;
    }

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
      const message = getApiErrorMessage(
        error,
        "Unable to create your account. Please try again.",
      );
      setFormError(message);
      toastError(message);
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
              I&apos;m applying as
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
          </fieldset>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="grid gap-1">
              <label htmlFor="input-signup-first" className={LABEL}>
                First name
              </label>
              <input
                id="input-signup-first"
                className={FIELD}
                required
                autoComplete="given-name"
                value={form.firstName}
                onChange={updateField("firstName")}
              />
            </div>
            <div className="grid gap-1">
              <label htmlFor="input-signup-last" className={LABEL}>
                Last name
              </label>
              <input
                id="input-signup-last"
                className={FIELD}
                required
                autoComplete="family-name"
                value={form.lastName}
                onChange={updateField("lastName")}
              />
            </div>
          </div>

          <div className="grid gap-1">
            <label htmlFor="input-signup-email" className={LABEL}>
              Email address
            </label>
            <input
              id="input-signup-email"
              type="email"
              className={FIELD}
              required
              autoComplete="email"
              placeholder="you@example.com"
              value={form.email}
              onChange={updateField("email")}
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <PasswordField
              id="input-signup-password"
              label="Create a password"
              fieldName="password"
              value={form.password}
              onChange={updateField("password")}
              isVisible={showPassword}
              onToggleVisible={() => setShowPassword((shown) => !shown)}
            />
            <PasswordField
              id="input-signup-password-confirm"
              label="Confirm your password"
              fieldName="password confirmation"
              value={form.confirmPassword}
              onChange={updateField("confirmPassword")}
              isVisible={showConfirmPassword}
              onToggleVisible={() => setShowConfirmPassword((shown) => !shown)}
              // Reported once they have diverged rather than on every
              // keystroke: a mismatch while somebody is halfway through
              // typing the second one is not a mistake yet.
              invalid={mismatched}
              error={mismatched ? "Those two passwords don't match." : null}
            />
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
