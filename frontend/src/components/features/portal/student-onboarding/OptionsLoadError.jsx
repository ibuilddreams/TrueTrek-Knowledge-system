"use client";

/**
 * What a select says when the list behind it could not be fetched.
 *
 * Both lists on this application are served rather than held in the browser
 * (`useStudentOnboardingOptions`), so a failed request leaves a dropdown that
 * looks exactly like a list with nothing in it — and an applicant with no way
 * to finish the step and no idea why. This says so, and offers the retry.
 *
 * Its own component because two steps render it and a sentence that has to
 * read the same in both is a sentence that belongs in one place. The step's
 * own refusal still applies underneath it.
 */
export default function OptionsLoadError({ label, onRetry }) {
  return (
    <p className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-cn-p-bad">
      We couldn&apos;t load the list of {label}.
      <button
        type="button"
        onClick={onRetry}
        className="font-semibold text-cn-p-accent underline transition hover:text-cn-p-accent-hover"
      >
        Try again
      </button>
    </p>
  );
}
