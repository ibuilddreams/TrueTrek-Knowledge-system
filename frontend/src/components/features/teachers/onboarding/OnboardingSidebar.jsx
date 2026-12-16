"use client";

import { Check, GraduationCap } from "lucide-react";

/**
  * The application's left rail — the design's `.apside` (`new-design.html`,
  * the apply flow), in the portal's own `cn-p-*` palette.
   *
   * It is a **contents page, not a progress bar**: an accent panel carrying
   * the title, what the application is for, every step with the one line that
   * says what it asks for, and what happens after it is sent. The design puts
   * it beside the form rather than above it because an applicant deciding
   * whether to start needs to see all six at once — a horizontal rail of
   * numbered dots can only say "six of these" without saying what they are.
   *
   * Completed steps are clickable so an applicant can go back and change an
   * answer without walking forward through the whole wizard again; steps
   * ahead are not, since each one is saved as it is left.
   *
   * **The copy is a prop, and the defaults are the teacher application's.**
   * The advisor application (`../advisor-onboarding/`) and the student one
   * (`features/portal/student-onboarding/`) are the same rail over different
   * sets of steps asking for different evidence, so each passes its own words
   * rather than carrying a second copy of this layout — and a teacher screen
   * that passes nothing renders exactly what it always did. `steps` is read
   * generically, so the student application's seven render as readily as the
   * other two's six.
   *
   * It sticks below `OnboardingTopBar` rather than at the top of the window:
   * that bar is sticky too, and is the applicant's only way to their profile,
   * their messages or the way out, so a rail that slid underneath it would
   * cover the one door this screen has. `--cn-onboarding-top` is the bar's own
   * measurement of where it ends; the fallback of `0px` is what a rail
   * rendered without one gets.
   */
export default function OnboardingSidebar({
  steps,
  activeIndex,
  onStepSelect,
  disabled = false,
  eyebrow = "FACULTY ONBOARDING",
  title = "Apply to teach.",
  intro = "Six short steps. A person reads every application and checks what you send before your portal opens.",
  outro = "An admin reviews what you sent — your teaching profiles, your documents and your video. You will hear by email, and your portal opens the moment you are approved.",
  icon: Icon = GraduationCap,
}) {
  return (
    <aside className="relative grid min-w-0 content-start gap-6 overflow-hidden rounded-cn-p bg-cn-p-accent p-6 text-white sm:p-8 min-[60rem]:sticky min-[60rem]:top-[calc(var(--cn-onboarding-top,0px)+1.5rem)]">
      {/* The design's faint watermark, bled off the bottom-right corner. */}
      <Icon
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-12 -right-10 h-56 w-56 opacity-[0.14]"
        strokeWidth={1.2}
      />

      <div className="relative">
        <span className="mb-2 block text-[11px] font-semibold tracking-[0.1em] text-white/70">
          {eyebrow}
        </span>
        <h1 className="text-[26px] font-bold leading-[1.15] tracking-[-0.015em]">
          {title}
        </h1>
        <p className="mt-2 text-sm font-light leading-relaxed text-white/80">
          {intro}
        </p>
      </div>

      <ol className="relative m-0 grid list-none gap-2 p-0" aria-label="Application progress">
        {steps.map((step, index) => {
          const isComplete = index < activeIndex;
          const isActive = index === activeIndex;
          const canSelect = Boolean(onStepSelect) && isComplete && !disabled;

          return (
            <li key={step.key}>
              <button
                type="button"
                onClick={canSelect ? () => onStepSelect(index) : undefined}
                disabled={!canSelect}
                aria-current={isActive ? "step" : undefined}
                title={canSelect ? `Back to ${step.label}` : step.label}
                className={`flex w-full items-center gap-4 rounded-cn-p-sm p-3 text-left transition ${
                  isActive
                    ? "bg-white/[0.12] opacity-100"
                    : isComplete
                      ? "opacity-100 hover:bg-white/[0.08]"
                      : "opacity-65"
                } ${canSelect ? "cursor-pointer" : "cursor-default"}`}
              >
                <span
                  className={`grid h-9 w-9 flex-none place-items-center rounded-full border-[1.5px] text-[13px] font-bold ${
                    isActive
                      ? "border-white bg-white text-cn-p-soft-ink"
                      : isComplete
                        ? "border-transparent bg-white/25 text-white"
                        : "border-white/50 text-white"
                  }`}
                >
                  {isComplete ? <Check className="h-4 w-4" /> : index + 1}
                </span>
                <span className="min-w-0">
                  <b className="block text-sm font-semibold">{step.label}</b>
                  <small className="block text-xs leading-snug text-white/70">
                    {step.description}
                  </small>
                </span>
              </button>
            </li>
          );
        })}
      </ol>

      <div className="relative grid gap-2 border-t border-white/20 pt-6 text-sm">
        <b className="font-semibold">What happens next</b>
        <p className="font-light leading-relaxed text-white/80">{outro}</p>
      </div>
    </aside>
  );
}
