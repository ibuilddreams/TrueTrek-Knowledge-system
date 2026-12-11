"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { AlertCircle, ArrowRight, Check, Loader2 } from "lucide-react";
import { BRIEFING_SEAT_OPTIONS, LICENCE_LEVELS } from "@/data/schoolLicensing";
import { requestLicensingBriefing } from "@/services/partnershipsService";
import { getApiErrorMessage } from "@/lib/apiErrors";

// "Request a licensing briefing."
//
// **Submitting sends the enquiry to us.** It used to open the visitor's own
// mail client with everything pre-filled, because there was no endpoint to
// send it to and a form that silently discarded a lead would have been worse
// than one that did nothing. That is no longer true — `partnerships`
// records the request and notifies every admin — and the `mailto:` was the
// wrong thing on this page regardless: an athletic director opening it from a
// phone or a locked-down school laptop gets either nothing at all or a jump
// out of the site into a compose window, and in both cases the job of
// actually pressing send lands on them.
//
// The success state replaces the form rather than sitting above it, so
// nobody sends the same enquiry twice wondering whether the first one
// landed.

const INCLUDES = [
  "30-minute video call",
  "A live portal walkthrough",
  "A written quote for your school",
];

const FIELD =
  "h-[50px] w-full rounded-cn-sm border border-cn-muted bg-white px-4 text-cn-ink transition-colors duration-150 hover:border-cn-ink-2 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-cn-accent";
const LABEL = "text-cn-sm font-semibold text-cn-ink";

/**
 * The sentence describing what the estimator was showing when the request was
 * sent, so a reply can start from the same numbers instead of asking for them
 * again.
 *
 * It quotes the **discounted** per-student rate, because that is the figure
 * the visitor was looking at — quoting the list rate here would have the team
 * open an enquiry that contradicts the screen it came from.
 */
function describeEstimate(estimate) {
  const level = LICENCE_LEVELS.find((item) => item.id === estimate?.levelId);
  if (!estimate || !level) return "";
  const rate = `$${estimate.perStudent.toFixed(2)} per student / year`;
  const discount = estimate.discount?.percent
    ? ` (${estimate.discount.percent}% volume discount off $${level.rate})`
    : "";
  return (
    `${level.name} at ${rate}${discount} for ` +
    `${estimate.seats.toLocaleString()} students — about ` +
    `$${estimate.fee.toLocaleString()} a year.`
  );
}

export default function SchoolsBriefing({ sectionRef, estimate }) {
  const [form, setForm] = useState({
    name: "",
    role: "",
    school: "",
    email: "",
    seats: "",
    notes: "",
  });
  const [isSent, setIsSent] = useState(false);
  const [error, setError] = useState("");

  const sendMutation = useMutation({ mutationFn: requestLicensingBriefing });

  function update(key) {
    return (event) =>
      setForm((prev) => ({ ...prev, [key]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    try {
      await sendMutation.mutateAsync({
        name: form.name.trim(),
        role: form.role.trim(),
        school: form.school.trim(),
        email: form.email.trim(),
        // "" is the "not sure yet" option, which is a real answer here and is
        // sent as no figure rather than as a guess.
        studentCount: form.seats ? Number(form.seats) : null,
        notes: form.notes.trim(),
        estimateSummary: describeEstimate(estimate),
      });
      setIsSent(true);
    } catch (requestError) {
      setError(
        getApiErrorMessage(
          requestError,
          "We couldn't send that just now. Please try again in a moment.",
        ),
      );
    }
  }

  return (
    <section
      id="schools-briefing"
      ref={sectionRef}
      className="cn-section scroll-mt-24"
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
            <h2 className="relative text-cn-2xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-on-ink">
              Request a licensing briefing.
            </h2>
            <p className="relative text-cn-on-ink-2">
              Our partnerships team walks your leadership through the
              curriculum, the portal and pricing for your student body.
            </p>
            <ul className="relative m-0 grid list-none gap-2 p-0 text-cn-sm text-cn-on-ink-2">
              {INCLUDES.map((item) => (
                <li key={item} className="flex items-center gap-1.5">
                  <Check
                    className="h-4 w-4 text-cn-accent-soft"
                    strokeWidth={2.4}
                  />
                  {item}
                </li>
              ))}
            </ul>
          </div>

          {isSent ? (
            // Replaces the form rather than sitting above it, so nobody sends
            // the same enquiry twice wondering whether the first one landed.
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
                Your request is with our partnerships team. Somebody will reply
                to{" "}
                <strong className="font-semibold text-cn-ink">
                  {form.email}
                </strong>{" "}
                to arrange the briefing, usually within two working days.
              </p>
              <p className="text-cn-sm text-cn-muted">
                Nothing is charged and nothing is committed by asking.
              </p>
            </div>
          ) : (
          <form onSubmit={handleSubmit} className="grid gap-6 bg-white px-10 py-16">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="grid gap-1">
                <label htmlFor="b-name" className={LABEL}>
                  Your name
                </label>
                <input
                  id="b-name"
                  className={FIELD}
                  autoComplete="name"
                  required
                  value={form.name}
                  onChange={update("name")}
                />
              </div>
              <div className="grid gap-1">
                <label htmlFor="b-role" className={LABEL}>
                  Role
                </label>
                <input
                  id="b-role"
                  className={FIELD}
                  placeholder="Athletic director, principal"
                  value={form.role}
                  onChange={update("role")}
                />
              </div>
              <div className="grid gap-1 sm:col-span-2">
                <label htmlFor="b-school" className={LABEL}>
                  School or academy
                </label>
                <input
                  id="b-school"
                  className={FIELD}
                  required
                  value={form.school}
                  onChange={update("school")}
                />
              </div>
              <div className="grid gap-1">
                <label htmlFor="b-email" className={LABEL}>
                  Work email
                </label>
                <input
                  id="b-email"
                  type="email"
                  className={FIELD}
                  autoComplete="email"
                  required
                  value={form.email}
                  onChange={update("email")}
                />
              </div>
              <div className="grid gap-1">
                <label htmlFor="b-seats" className={LABEL}>
                  Students
                </label>
                <select
                  id="b-seats"
                  className={FIELD}
                  value={form.seats}
                  onChange={update("seats")}
                >
                  <option value="">Not sure yet</option>
                  {BRIEFING_SEAT_OPTIONS.map((count) => (
                    <option key={count} value={String(count)}>
                      {count.toLocaleString()}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid gap-1 sm:col-span-2">
                <label htmlFor="b-notes" className={LABEL}>
                  Anything else?
                </label>
                <textarea
                  id="b-notes"
                  rows={4}
                  className={`${FIELD} h-auto py-3`}
                  value={form.notes}
                  onChange={update("notes")}
                />
              </div>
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
                  Send the request
                  <ArrowRight className="h-[18px] w-[18px]" />
                </>
              )}
            </button>

            <p className="text-cn-xs text-cn-muted">
              This goes straight to our partnerships team. We only use your
              details to reply about licensing.
            </p>
          </form>
          )}
        </div>
      </div>
    </section>
  );
}
