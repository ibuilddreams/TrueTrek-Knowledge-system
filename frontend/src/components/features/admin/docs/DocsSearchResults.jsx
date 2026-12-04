"use client";

import { ArrowRight, MapPin, SearchX } from "lucide-react";
import { getAdminDocCategory } from "@/data/adminDocs";
import EmptyState from "@/components/ui/EmptyState";

/** What the search box found, or an honest nothing. */
export default function DocsSearchResults({ query, results, onSelect }) {
  if (results.length === 0) {
    return (
      <div className="rounded-cn-p border border-cn-p-line bg-cn-p-card">
        <EmptyState
          tone="portal"
          size="lg"
          icon={SearchX}
          label={`No guide matches “${query}”`}
          description="Try a single word — the name of the screen you are looking for, or what you are trying to do."
        />
      </div>
    );
  }

  return (
    <section className="flex flex-col gap-3">
      <p
        role="status"
        className="text-sm text-cn-p-ink-2"
      >
        <span className="font-bold text-cn-p-ink">{results.length}</span>{" "}
        {results.length === 1 ? "guide matches" : "guides match"} “{query}”
      </p>

      <ul className="flex flex-col gap-2.5">
        {results.map((article) => {
          const category = getAdminDocCategory(article.categoryId);
          return (
            <li key={article.id}>
              <button
                type="button"
                onClick={() => onSelect(article.id)}
                className="flex w-full items-start gap-4 rounded-cn-p border border-cn-p-line bg-cn-p-card p-5 text-left transition-[border-color,box-shadow] duration-150 hover:border-cn-p-accent-soft hover:shadow-cn-p"
              >
                <span className="min-w-0 flex-1">
                  <span className="flex flex-wrap items-center gap-2">
                    <span className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">
                      {article.title}
                    </span>
                    {category && (
                      <span className="inline-flex h-6 items-center rounded-full bg-cn-p-neutral-bg px-2.5 text-xs font-semibold text-cn-p-ink-2">
                        {category.title}
                      </span>
                    )}
                  </span>
                  <span className="mt-1.5 block text-sm leading-[1.65] text-cn-p-ink-2">
                    {article.summary}
                  </span>
                  <span className="mt-2 inline-flex items-center gap-1.5 text-[13px] font-semibold text-cn-p-muted">
                    <MapPin aria-hidden="true" className="h-3.5 w-3.5" />
                    {article.location}
                  </span>
                </span>
                <ArrowRight
                  aria-hidden="true"
                  className="mt-1 h-5 w-5 flex-none text-cn-p-muted"
                />
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
