"use client";

import { useId, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useMutation, useQuery } from "@tanstack/react-query";
import { AlertCircle, ArrowRight, Check, Loader2 } from "lucide-react";
import { ROUTES } from "@/constants/routes";
import {
  FACULTY_BRAND,
  MAX_SOCIAL_LINKS,
  MAX_YEARS_OF_EXPERIENCE,
  SOCIAL_PLATFORM_FALLBACK,
  TRACKS,
} from "@/data/joinTeam";
import { useApplyAction } from "./useApplyAction";
import { getJoinTeamOptions, submitTeamEnquiry } from "@/services/joinTeamService";
import { getApiErrorMessage, getApiFieldErrors } from "@/lib/apiErrors";
import SocialLinksField from "./SocialLinksField";

const FIELD =
  "h-[50px] w-full rounded-cn-sm border border-cn-muted bg-white px-4 text-cn-ink transition-colors duration-150 hover:border-cn-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent";
const FIELD_INVALID = "border-cn-live hover:border-cn-live";
const LABEL = "text-cn-sm font-semibold text-cn-ink";
const REQUIRED_MARK = (
  <span className="text-cn-warn" aria-hidden="true">
    *
  </span>
);

const INCLUDES = [
  "No account and no documents",
  "A reply from a person, not an autoresponder",
  "Usually within two working days",
];

// `{ api_key: formKey }` for `getApiFieldErrors`. `social_links` is absent on
// purpose: a nested `many=True` serializer answers with a list of per-row
// objects rather than a string, so that one is read by `socialLinksError`
// below and shown above the repeater instead of under a field that does not
// exist.
const API_FIELD_MAP = {
  track: "track",
  name: "name",
  email: "email",
  focus: "focus",
  location: "location",
  years_of_experience: "yearsOfExperience",
  linkedin_url: "linkedinUrl",
  feedback: "feedback",
};

/**
 * Whatever the server said about the profile links, as one sentence.
 *
 * DRF returns `social_links` as either a plain list of strings (the
 * list-level errors — too many, the wrong type) or a list of one object per
 * row (`[{}, {"url": ["Enter a valid URL."]}]`). Both have to reach the
 * reader: a 400 that renders as nothing leaves somebody pressing a button
 * that does not work.
 */
function socialLinksError(error) {
  const raw = error?.data?.data?.social_links;
  if (!raw) return "";
  if (typeof raw === "string") return raw;
  if (!Array.isArray(raw)) return "";

  for (const entry of raw) {
    if (typeof entry === "string" && entry) return entry;
    if (entry && typeof entry === "object") {
      for (const messages of Object.values(entry)) {
        if (Array.isArray(messages) && messages[0]) return messages[0];
        if (typeof messages === "string" && messages) return messages;
      }
    }
  }
  return "";
}

/**
 * The two answers the server insists on, checked here as well.
 *
 * The form carries `noValidate`, and that is load-bearing rather than a
 * habit: the LinkedIn and profile fields are `type="url"`, and the browser's
 * own validation refuses `linkedin.com/in/dana` — the exact paste
 * `social.NormalizedUrlField` exists to accept. Switching native validation
 * off to keep that working means the required fields have to be checked
 * here, or a blank name is a round trip to the server to be told so.
 */
function validate(form) {
  const errors = {};
  if (!form.name.trim()) errors.name = "Tell us your name.";
  if (!form.email.trim()) {
    errors.email = "We need an address to reply to.";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
    // Deliberately loose. The server and the mail that follows are what
    // really decide whether an address works, and a strict pattern here
    // only ever refuses somebody's real address.
    errors.email = "That doesn't look like an email address.";
  }
  return errors;
}

const EMPTY_FORM = {
  name: "",
  email: "",
  focus: "",
  location: "",
  yearsOfExperience: "",
  linkedinUrl: "",
  feedback: "",
};

/**
 * "Tell us about you." The enquiry form, and the half of this page that does
 * something.
 *
 * **It is not the application** — that needs an account, documents, a
 * verification video and a signed declaration, and lives in
 * `teacher_onboarding` / `advisor_onboarding`. This writes one row, announces
 * it to every admin and ends in somebody writing back; the copy says so in
 * both the panel and the success state, so nobody sends this believing they
 * have applied.
 *
 * `track` is owned by the page rather than by this component, because the
 * cards above set it: choosing "Enquire as an advisor" up there has to move
 * the radio down here, or the two halves of one page disagree about what the
 * reader just chose.
 *
 * The success state **replaces** the form rather than sitting above it, the
 * rule `SchoolsBriefing` follows — so nobody sends the same enquiry twice
 * wondering whether the first one landed.
 */
export default function JoinForm({ sectionRef, track, onTrackChange }) {
  const headingId = useId();
  const [form, setForm] = useState(EMPTY_FORM);
  const [links, setLinks] = useState([]);
  const [fieldErrors, setFieldErrors] = useState({});
  const [linksError, setLinksError] = useState("");
  const [error, setError] = useState("");
  const [sentTo, setSentTo] = useState("");
  // Rows are keyed by an id of their own, never by their index — see
  // `SocialLinksField`. A ref rather than state: it is a counter, and bumping
  // it must not be a render of its own.
  const nextLinkId = useRef(1);

  // The platforms the server will actually accept. `data/joinTeam.js`'s list
  // is the fallback for a failed request, so a picker is always rendered and
  // a wrong one is never silently preferred to the served answer.
  const optionsQuery = useQuery({
    queryKey: ["joinTeamOptions"],
    queryFn: getJoinTeamOptions,
    staleTime: 60 * 60 * 1000,
    retry: 1,
  });
  const platforms = useMemo(() => {
    const served = optionsQuery.data?.data?.social_platforms;
    return Array.isArray(served) && served.length
      ? served
      : SOCIAL_PLATFORM_FALLBACK;
  }, [optionsQuery.data]);

  const sendMutation = useMutation({ mutationFn: submitTeamEnquiry });

  function update(key) {
    return (event) => {
      const { value } = event.target;
      setForm((prev) => ({ ...prev, [key]: value }));
      setFieldErrors((prev) => (prev[key] ? { ...prev, [key]: null } : prev));
    };
  }

  function addLink() {
    if (links.length >= MAX_SOCIAL_LINKS) return;
    setLinks((prev) => [
      ...prev,
      { id: nextLinkId.current++, platform: platforms[0].value, url: "" },
    ]);
  }

  function changeLink(id, patch) {
    setLinksError("");
    setLinks((prev) =>
      prev.map((link) => (link.id === id ? { ...link, ...patch } : link)),
    );
  }

  function removeLink(id) {
    setLinksError("");
    setLinks((prev) => prev.filter((link) => link.id !== id));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setFieldErrors({});
    setLinksError("");

    const errors = validate(form);
    if (Object.keys(errors).length) {
      setFieldErrors(errors);
      // Focused rather than only outlined: the required pair sits at the top
      // of a long form, and on a phone a submit that silently does nothing
      // reads as a broken button.
      document.getElementById(`join-${errors.name ? "name" : "email"}`)?.focus();
      return;
    }

    try {
      await sendMutation.mutateAsync({
        track,
        name: form.name.trim(),
        email: form.email.trim(),
        focus: form.focus.trim(),
        location: form.location.trim(),
        yearsOfExperience: form.yearsOfExperience,
        linkedinUrl: form.linkedinUrl.trim(),
        socialLinks: links,
        feedback: form.feedback.trim(),
      });
      // Captured before the form is cleared, because the success state names
      // the address the reply is going to.
      setSentTo(form.email.trim());
    } catch (requestError) {
      const mapped = getApiFieldErrors(requestError, API_FIELD_MAP);
      setFieldErrors(mapped);
      setLinksError(socialLinksError(requestError));
      setError(
        getApiErrorMessage(
          requestError,
          "We couldn't send that just now. Please try again in a moment.",
        ),
      );
    }
  }

  // Where "apply" leads for whoever is reading, or `kind: "none"` when it
  // leads nowhere they can go — the same answer the two role cards above
  // show, so the page cannot offer an action in one place and withhold it in
  // another. See `useApplyAction`.
  const apply = useApplyAction(track);

  return (
    <section
      id="join-form"
      ref={sectionRef}
      className="cn-section scroll-mt-24"
      aria-labelledby={headingId}
    >
      <div className="cn-container">
        <div
          data-cn-reveal
          className="cn-reveal grid overflow-hidden rounded-cn-lg border border-cn-rule shadow-cn-3 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]"
        >
          <div className="relative grid content-start gap-4 overflow-hidden bg-cn-accent px-10 py-16 text-cn-on-ink">
            <img
              src="/images/design/mark-white.png"
              alt=""
              aria-hidden="true"
              width={220}
              height={269}
              className="pointer-events-none absolute -right-10 -bottom-12 w-[220px] opacity-[0.14]"
            />
            <h2
              id={headingId}
              className="relative text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-on-ink"
            >
              Tell us about you.
            </h2>
            <p className="relative text-cn-on-ink-2">
              The quickest way in. Send a few lines and your profiles, and
              somebody on the faculty team reads them before they reply.
            </p>
            <ul className="relative m-0 grid list-none gap-2 p-0 text-cn-sm text-cn-on-ink-2">
              {INCLUDES.map((item) => (
                <li key={item} className="flex items-center gap-1.5">
                  <Check
                    className="h-4 w-4 flex-none text-cn-accent-soft"
                    strokeWidth={2.4}
                  />
                  {item}
                </li>
              ))}
            </ul>
            {apply.kind === "none" ? (
              // Signed in as somebody who cannot apply from here. The note
              // says why rather than offering a link that would bounce them
              // into their own portal.
              <p className="relative mt-2 border-t border-white/20 pt-5 text-cn-sm text-cn-on-ink-2">
                {apply.note}
              </p>
            ) : (
              <p className="relative mt-2 border-t border-white/20 pt-5 text-cn-sm text-cn-on-ink-2">
                Ready now? You can skip this and{" "}
                <Link
                  href={apply.href}
                  className="font-semibold text-white underline underline-offset-4"
                >
                  {apply.label.toLowerCase()}
                </Link>{" "}
                instead — {apply.kind === "signup"
                  ? "that creates an account and starts the real application."
                  : "it's the same application, started from your own portal."}
              </p>
            )}
          </div>

          {sentTo ? (
            <div
              role="status"
              className="grid content-center gap-4 bg-white px-10 py-16"
            >
              <span className="grid h-12 w-12 place-items-center rounded-full bg-cn-paper-3 text-cn-accent">
                <Check className="h-6 w-6" strokeWidth={2.6} />
              </span>
              <h3 className="text-cn-xl leading-[1.1] font-extrabold tracking-[-0.025em] text-cn-ink">
                Thanks — we&apos;ve got it.
              </h3>
              <p className="text-cn-ink-2">
                Your note is with the {FACULTY_BRAND} team. Somebody will reply
                to{" "}
                <strong className="font-semibold text-cn-ink">{sentTo}</strong>,
                usually within two working days.
              </p>
              <p className="text-cn-sm text-cn-muted">
                Nothing is committed by asking, and this was not an
                application
                {apply.kind === "none" ? (
                  "."
                ) : (
                  <>
                    {" "}
                    — if you would rather get started now, you can{" "}
                    <Link
                      href={apply.href}
                      className="font-semibold text-cn-accent underline underline-offset-4"
                    >
                      {apply.label.toLowerCase()}
                    </Link>{" "}
                    without waiting for our reply.
                  </>
                )}
              </p>
            </div>
          ) : (
            <form
              noValidate
              onSubmit={handleSubmit}
              className="grid gap-6 bg-white px-10 py-16"
            >
              <fieldset className="m-0 grid min-w-0 gap-2 border-0 p-0">
                <legend className="mb-1 text-cn-sm font-semibold text-cn-ink">
                  I&apos;d like to {REQUIRED_MARK}
                </legend>
                <div className="grid gap-3 sm:grid-cols-2">
                  {TRACKS.map((option) => {
                    const isChecked = track === option.id;
                    return (
                      <label key={option.id} className="cursor-pointer">
                        <input
                          type="radio"
                          name="join-track"
                          value={option.id}
                          checked={isChecked}
                          onChange={() => onTrackChange(option.id)}
                          className="sr-only"
                        />
                        <span
                          className={`grid h-full gap-0.5 rounded-cn border-[1.5px] p-4 transition-[border-color,background-color] duration-150 ${
                            isChecked
                              ? "border-cn-accent bg-cn-paper-3"
                              : "border-cn-rule bg-white hover:border-cn-rule-strong"
                          }`}
                        >
                          <b className="text-cn-sm text-cn-ink">
                            {option.label === "Teacher"
                              ? "Build a course"
                              : "Advise students"}
                          </b>
                          <small className="text-cn-xs text-cn-muted">
                            {option.eyebrow}
                          </small>
                        </span>
                      </label>
                    );
                  })}
                </div>
              </fieldset>

              <div className="grid gap-4 sm:grid-cols-2">
                <Field
                  id="join-name"
                  label="Your name"
                  required
                  autoComplete="name"
                  value={form.name}
                  onChange={update("name")}
                  error={fieldErrors.name}
                />
                <Field
                  id="join-email"
                  label="Email"
                  type="email"
                  required
                  autoComplete="email"
                  value={form.email}
                  onChange={update("email")}
                  error={fieldErrors.email}
                />
                <Field
                  id="join-focus"
                  label={
                    track === "ADVISOR"
                      ? "What you'd advise on"
                      : "What you'd teach"
                  }
                  placeholder={
                    track === "ADVISOR"
                      ? "Sports law, sponsorship contracts"
                      : "Public speaking, financial literacy"
                  }
                  className="sm:col-span-2"
                  value={form.focus}
                  onChange={update("focus")}
                  error={fieldErrors.focus}
                />
                <Field
                  id="join-location"
                  label="Where you're based"
                  placeholder="Atlanta, GA"
                  hint="Every class here runs on US Eastern time, so this tells us what hours suit you."
                  value={form.location}
                  onChange={update("location")}
                  error={fieldErrors.location}
                />
                <Field
                  id="join-years"
                  label="Years doing it"
                  hint="Roughly is fine."
                  type="number"
                  min={0}
                  max={MAX_YEARS_OF_EXPERIENCE}
                  inputMode="numeric"
                  placeholder="9"
                  value={form.yearsOfExperience}
                  onChange={update("yearsOfExperience")}
                  error={fieldErrors.yearsOfExperience}
                />
              </div>

              <div className="grid gap-4 border-t border-cn-rule pt-6">
                <div>
                  <h3 className="text-cn-base leading-[1.2] font-bold tracking-[-0.015em] text-cn-ink">
                    Where you already publish
                  </h3>
                  <p className="mt-1 text-cn-sm text-cn-ink-2">
                    This is the part that gets you an answer quickly — it is
                    the only thing on this form we can open and read for
                    ourselves. All of it is optional.
                  </p>
                </div>

                <Field
                  id="join-linkedin"
                  label="LinkedIn"
                  type="url"
                  inputMode="url"
                  autoComplete="url"
                  placeholder="linkedin.com/in/your-profile"
                  hint="Paste it however you have it — we'll add the https:// ourselves."
                  value={form.linkedinUrl}
                  onChange={update("linkedinUrl")}
                  error={fieldErrors.linkedinUrl}
                />

                {linksError && (
                  <p
                    role="alert"
                    className="flex items-start gap-2.5 rounded-cn-sm bg-[#fdecec] px-4 py-3 text-cn-sm text-[#b91c1c]"
                  >
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{linksError}</span>
                  </p>
                )}

                <SocialLinksField
                  links={links}
                  platforms={platforms}
                  onChange={changeLink}
                  onAdd={addLink}
                  onRemove={removeLink}
                  disabled={sendMutation.isPending}
                />
              </div>

              <div className="border-t border-cn-rule pt-6">
                <TextAreaField
                  id="join-feedback"
                  label="Your feedback"
                  rows={5}
                  maxLength={5000}
                  // The example goes in the box and the explanation goes
                  // under it, the same split every other field here uses —
                  // and it keeps the placeholder short enough that an empty
                  // box does not read as a filled one.
                  placeholder="I've coached contract negotiation for eleven years and I'd like to build the course I wish my athletes had had…"
                  hint="Why you'd like to teach here, what you'd want to build, or a question for us — it all reaches the same people."
                  value={form.feedback}
                  onChange={update("feedback")}
                  error={fieldErrors.feedback}
                />
              </div>

              {error && (
                <p
                  role="alert"
                  className="flex items-start gap-2.5 rounded-cn-sm bg-[#fdecec] px-4 py-3 text-cn-sm text-[#b91c1c]"
                >
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{error}</span>
                </p>
              )}

              <button
                type="submit"
                disabled={sendMutation.isPending}
                className="inline-flex h-[50px] w-fit items-center justify-center gap-2 rounded-cn-sm bg-cn-accent px-6 text-cn-base font-semibold text-white shadow-cn-1 transition-[background-color,transform] duration-150 ease-cn-out enabled:hover:-translate-y-px enabled:hover:bg-cn-accent-2 disabled:opacity-70"
              >
                {sendMutation.isPending ? (
                  <>
                    <Loader2 className="h-[18px] w-[18px] animate-spin" />
                    Sending...
                  </>
                ) : (
                  <>
                    Send it over
                    <ArrowRight className="h-[18px] w-[18px]" />
                  </>
                )}
              </button>

              <p className="text-cn-xs text-cn-muted">
                This goes to our faculty team and nowhere else. We only use
                your details to reply about joining the {FACULTY_BRAND}. Read
                our{" "}
                <Link
                  href={ROUTES.PRIVACY}
                  className="font-semibold text-cn-accent underline underline-offset-4"
                >
                  privacy policy
                </Link>
                .
              </p>
            </form>
          )}
        </div>
      </div>
    </section>
  );
}

/** `aria-describedby` for a control carrying an optional hint and error. */
function describedBy(id, hint, error) {
  return (
    [hint ? `${id}-hint` : null, error ? `${id}-error` : null]
      .filter(Boolean)
      .join(" ") || undefined
  );
}

/**
 * The frame every control on this form sits in: **label, control, hint,
 * error**, in that order, with one spacing rule.
 *
 * **The hint goes under the control, and that is what keeps a two-column row
 * aligned.** With hints above, a field that had one pushed its input a line
 * and a half further down than the field beside it — "Where are you based?"
 * and "Years doing it" sat at visibly different heights, because only one of
 * the two explained itself. Below the control, the header of every field in a
 * row is exactly one label tall, so the inputs line up whatever is said about
 * them, and adding a hint to a field later cannot knock its neighbour out of
 * line. Labels are kept short for the same reason: a label that wraps in one
 * column and not the other puts the row back where it started.
 *
 * Reading order is unaffected for assistive technology — `aria-describedby`
 * is announced after the label wherever the hint sits in the DOM.
 *
 * `content-start` because a grid cell stretches to its tallest sibling, and
 * without it the auto rows inside a short field would stretch with it.
 */
function FieldShell({
  id,
  label,
  required = false,
  hint,
  error,
  className = "",
  children,
}) {
  return (
    <div className={`grid content-start gap-1.5 ${className}`}>
      <label htmlFor={id} className={LABEL}>
        {label} {required && REQUIRED_MARK}
      </label>
      {children}
      {hint && (
        <p id={`${id}-hint`} className="text-cn-xs leading-[1.5] text-cn-muted">
          {hint}
        </p>
      )}
      {error && (
        <p
          id={`${id}-error`}
          role="alert"
          className="text-cn-xs leading-[1.5] text-[#b91c1c]"
        >
          {error}
        </p>
      )}
    </div>
  );
}

/** One labelled input. */
function Field({
  id,
  label,
  hint,
  error,
  required = false,
  className = "",
  type = "text",
  ...inputProps
}) {
  return (
    <FieldShell
      id={id}
      label={label}
      required={required}
      hint={hint}
      error={error}
      className={className}
    >
      <input
        id={id}
        type={type}
        required={required}
        aria-invalid={error ? "true" : undefined}
        aria-describedby={describedBy(id, hint, error)}
        className={`${FIELD} ${error ? FIELD_INVALID : ""}`}
        {...inputProps}
      />
    </FieldShell>
  );
}

/**
 * One labelled textarea.
 *
 * Its own component rather than hand-rolled markup beside `Field`, which is
 * what it was: that copy had its own label spacing and its own `mt-1` on the
 * control, so the one multi-line question on the form was laid out to a
 * different rule from the six single-line ones above it.
 */
function TextAreaField({ id, label, hint, error, className = "", ...props }) {
  return (
    <FieldShell
      id={id}
      label={label}
      hint={hint}
      error={error}
      className={className}
    >
      <textarea
        id={id}
        aria-invalid={error ? "true" : undefined}
        aria-describedby={describedBy(id, hint, error)}
        className={`${FIELD} h-auto py-3 leading-relaxed ${
          error ? FIELD_INVALID : ""
        }`}
        {...props}
      />
    </FieldShell>
  );
}
