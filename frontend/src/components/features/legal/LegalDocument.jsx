"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { ROUTES } from "@/constants/routes";

/**
 * Terms / Privacy — same inline two-column frame as signup (`SignupForm`):
 * cobalt rail on the left, white document card on the right.
 */
export default function LegalDocument({
  eyebrow = "Legal",
  title,
  lead,
  sections = [],
  relatedHref,
  relatedLabel,
  backHref = ROUTES.SIGNUP,
  backLabel = "Back to create account",
}) {
  const router = useRouter();

  function handleBack() {
    if (typeof window !== "undefined" && window.history.length > 1) {
      router.back();
      return;
    }
    router.push(backHref);
  }

  return (
    <section className="py-16">
      <div className="cn-container grid items-stretch gap-6 lg:grid-cols-[minmax(0,4fr)_minmax(0,8fr)]">
        <aside className="relative grid content-start gap-6 overflow-hidden rounded-cn-lg bg-cn-accent p-10 text-cn-on-ink">
          <img
            src="/images/design/mark-white.png"
            alt=""
            aria-hidden="true"
            width={220}
            height={269}
            className="pointer-events-none absolute -right-10 -bottom-12 w-[220px] opacity-[0.14]"
          />

          <button
            type="button"
            onClick={handleBack}
            className="relative inline-flex w-fit items-center gap-2 text-cn-sm font-semibold text-cn-on-ink-2 transition-colors duration-150 hover:text-cn-on-ink"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            {backLabel}
          </button>

          <p className="relative text-cn-sm font-semibold text-cn-on-ink-2">
            {eyebrow}
          </p>
          <h1 className="relative text-cn-3xl leading-[1.04] font-extrabold tracking-[-0.035em] text-cn-on-ink">
            {title}
          </h1>
          {lead ? (
            <p className="relative text-cn-on-ink-2">{lead}</p>
          ) : null}

          <div className="relative mt-auto grid gap-2 border-t border-white/20 pt-6 text-cn-sm">
            {relatedHref && relatedLabel ? (
              <p className="text-cn-on-ink-2">
                Related:{" "}
                <Link
                  href={relatedHref}
                  className="font-semibold text-cn-on-ink underline-offset-2 hover:underline"
                >
                  {relatedLabel}
                </Link>
              </p>
            ) : null}
            <Link
              href={ROUTES.FAQ}
              className="font-semibold text-cn-on-ink-2 no-underline hover:text-cn-on-ink hover:underline"
            >
              Read the FAQ
            </Link>
          </div>
        </aside>

        <article className="grid content-start gap-8 rounded-cn-lg border border-cn-rule bg-white p-8 shadow-cn-2 md:p-10">
          {sections.map((section, index) => (
            <div
              key={section.heading}
              className={
                index === 0
                  ? "grid gap-3"
                  : "grid gap-3 border-t border-cn-rule pt-8"
              }
            >
              <h2 className="text-cn-xl leading-[1.2] font-extrabold tracking-[-0.025em] text-cn-ink">
                {section.heading}
              </h2>
              <div className="grid gap-4 text-cn-base leading-[1.65] text-cn-ink-2">
                {section.body}
              </div>
            </div>
          ))}

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-cn-rule pt-6">
            <button
              type="button"
              onClick={handleBack}
              className="inline-flex h-[48px] items-center justify-center gap-2 rounded-cn-sm border border-cn-rule bg-white px-5 text-cn-sm font-semibold text-cn-ink transition-[border-color,transform] duration-150 hover:-translate-y-px hover:border-cn-ink"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              {backLabel}
            </button>
            <Link
              href={ROUTES.SIGNUP}
              className="inline-flex h-[48px] items-center justify-center rounded-cn-sm bg-cn-accent px-5 text-cn-sm font-semibold text-white shadow-cn-1 transition-[background-color,transform] duration-150 hover:-translate-y-px hover:bg-cn-accent-2"
            >
              Create account
            </Link>
          </div>
        </article>
      </div>
    </section>
  );
}
