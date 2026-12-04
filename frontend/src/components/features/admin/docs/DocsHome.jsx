"use client";

import { BookMarked, Compass, LayoutGrid } from "lucide-react";
import {
  ADMIN_DOC_ARTICLE_COUNT,
  ADMIN_DOC_CATEGORIES,
} from "@/data/adminDocs";
import DocsCategoryCard from "./DocsCategoryCard";

/** The guides most people want on their first day, in the order they need them. */
const FIRST_STEPS = ["portal-tour", "courses-create", "enrollments-manage"];

export default function DocsHome({ onSelect }) {
  const firstSteps = ADMIN_DOC_CATEGORIES.flatMap((category) =>
    category.articles.filter((article) => FIRST_STEPS.includes(article.id)),
  ).sort(
    (left, right) =>
      FIRST_STEPS.indexOf(left.id) - FIRST_STEPS.indexOf(right.id),
  );

  return (
    <div className="flex flex-col gap-5">
      <section className="overflow-hidden rounded-cn-p border border-cn-p-line bg-cn-p-card">
        <div className="flex flex-col gap-5 p-6 min-[48rem]:flex-row min-[48rem]:items-center min-[48rem]:p-8">
          <span
            aria-hidden="true"
            className="grid h-14 w-14 flex-none place-items-center rounded-cn-p bg-cn-p-soft text-cn-p-soft-ink"
          >
            <BookMarked className="h-7 w-7" strokeWidth={1.8} />
          </span>
          <div className="min-w-0 flex-1">
            <h2 className="text-[22px] leading-tight font-extrabold tracking-[-0.02em] text-cn-p-ink">
              Everything you can do from the admin portal
            </h2>
            <p className="mt-1.5 max-w-[70ch] text-[15px] leading-[1.7] text-cn-p-ink-2">
              {ADMIN_DOC_ARTICLE_COUNT} step-by-step guides across{" "}
              {ADMIN_DOC_CATEGORIES.length} sections — one for every screen in
              the sidebar. Search above, pick a section below, or start with the
              three most people need first.
            </p>
          </div>
        </div>

        <div className="border-t border-cn-p-line bg-cn-p-page px-6 py-5 min-[48rem]:px-8">
          <p className="flex items-center gap-2 text-xs font-semibold tracking-[0.06em] text-cn-p-muted uppercase">
            <Compass aria-hidden="true" className="h-4 w-4" />
            Start here
          </p>
          <div className="mt-3 grid gap-2.5 min-[48rem]:grid-cols-3">
            {firstSteps.map((article, index) => (
              <button
                key={article.id}
                type="button"
                onClick={() => onSelect(article.id)}
                className="flex items-start gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-card p-3.5 text-left transition-colors duration-150 hover:border-cn-p-accent-soft hover:bg-cn-p-soft"
              >
                <span
                  aria-hidden="true"
                  className="grid h-6 w-6 flex-none place-items-center rounded-full bg-cn-p-accent text-xs font-bold text-white"
                >
                  {index + 1}
                </span>
                <span className="min-w-0">
                  <span className="block text-sm font-bold text-cn-p-ink">
                    {article.title}
                  </span>
                  <span className="mt-0.5 block text-[13px] leading-snug text-cn-p-ink-2">
                    {article.summary}
                  </span>
                </span>
              </button>
            ))}
          </div>
        </div>
      </section>

      <div className="flex items-center gap-2 text-xs font-semibold tracking-[0.06em] text-cn-p-muted uppercase">
        <LayoutGrid aria-hidden="true" className="h-4 w-4" />
        Browse by section
      </div>

      <div className="grid items-start gap-4 min-[56rem]:grid-cols-2">
        {ADMIN_DOC_CATEGORIES.map((category) => (
          <DocsCategoryCard
            key={category.id}
            category={category}
            onSelect={onSelect}
          />
        ))}
      </div>
    </div>
  );
}
