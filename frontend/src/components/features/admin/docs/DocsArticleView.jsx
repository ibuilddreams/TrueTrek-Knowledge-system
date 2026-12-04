"use client";

import { useEffect, useRef } from "react";
import { ArrowLeft, ArrowRight, MapPin } from "lucide-react";
import {
  adminDocNeighbours,
  getAdminDocArticle,
  getAdminDocCategory,
} from "@/data/adminDocs";
import {
  PortalCrumbs,
  PortalKicker,
  PortalPill,
} from "@/components/features/portal/shell/PortalUI";
import DocsBlock from "./DocsBlock";

/** One guide, read top to bottom, with the two either side of it at the foot. */
export default function DocsArticleView({ article, onSelect, onHome }) {
  const headingRef = useRef(null);

  // Moving between guides without this leaves a reader half way down the new
  // one, because the page keeps the scroll position of the one they left.
  // Focusing the heading rather than only scrolling is what carries a screen
  // reader and a keyboard user across with everybody else.
  useEffect(() => {
    headingRef.current?.focus();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [article.id]);

  const category = getAdminDocCategory(article.categoryId);
  const { previous, next } = adminDocNeighbours(article.id);
  const related = (article.related ?? [])
    .map((id) => getAdminDocArticle(id))
    .filter(Boolean);

  return (
    <article className="flex flex-col gap-5">
      <header className="rounded-cn-p border border-cn-p-line bg-cn-p-card p-6 min-[48rem]:p-8">
        <PortalCrumbs
          items={[
            { label: "Documentation library", onClick: onHome },
            { label: category?.title ?? "Guide" },
          ]}
        />

        <h2
          ref={headingRef}
          tabIndex={-1}
          className="text-[28px] leading-[1.2] font-extrabold tracking-[-0.02em] text-cn-p-ink outline-none"
        >
          {article.title}
        </h2>
        <p className="mt-2 max-w-[68ch] text-[15px] leading-[1.7] text-cn-p-ink-2">
          {article.summary}
        </p>

        <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-cn-p-line pt-4">
          <PortalPill tone="blue" title="Where this screen lives in the portal">
            <MapPin aria-hidden="true" className="h-3.5 w-3.5" />
            {article.location}
          </PortalPill>
        </div>
      </header>

      <div className="flex flex-col gap-6 rounded-cn-p border border-cn-p-line bg-cn-p-card p-6 min-[48rem]:p-8">
        {article.blocks.map((block, index) => (
          <DocsBlock key={index} block={block} />
        ))}
      </div>

      {related.length > 0 && (
        <section className="rounded-cn-p border border-cn-p-line bg-cn-p-card p-6">
          <PortalKicker>Related guides</PortalKicker>
          <ul className="mt-3 grid gap-2.5 min-[40rem]:grid-cols-2">
            {related.map((entry) => (
              <li key={entry.id}>
                <button
                  type="button"
                  onClick={() => onSelect(entry.id)}
                  className="flex h-full w-full items-start gap-3 rounded-cn-p-sm border border-cn-p-line bg-cn-p-page p-3.5 text-left transition-colors duration-150 hover:border-cn-p-accent-soft hover:bg-cn-p-soft"
                >
                  <ArrowRight
                    aria-hidden="true"
                    className="mt-0.5 h-4 w-4 flex-none text-cn-p-accent"
                  />
                  <span className="min-w-0">
                    <span className="block text-sm font-bold text-cn-p-ink">
                      {entry.title}
                    </span>
                    <span className="mt-0.5 block text-[13px] leading-snug text-cn-p-ink-2">
                      {entry.summary}
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <nav
        aria-label="Previous and next guide"
        className="grid gap-3 min-[40rem]:grid-cols-2"
      >
        {previous ? (
          <button
            type="button"
            onClick={() => onSelect(previous.id)}
            className="flex items-center gap-3 rounded-cn-p border border-cn-p-line bg-cn-p-card p-4 text-left transition-colors duration-150 hover:border-cn-p-ink"
          >
            <ArrowLeft
              aria-hidden="true"
              className="h-4 w-4 flex-none text-cn-p-muted"
            />
            <span className="min-w-0">
              <span className="block text-xs font-semibold tracking-[0.06em] text-cn-p-muted uppercase">
                Previous
              </span>
              <span className="mt-0.5 block truncate text-sm font-bold text-cn-p-ink">
                {previous.title}
              </span>
            </span>
          </button>
        ) : (
          <span aria-hidden="true" className="hidden min-[40rem]:block" />
        )}

        {next && (
          <button
            type="button"
            onClick={() => onSelect(next.id)}
            className="flex items-center justify-end gap-3 rounded-cn-p border border-cn-p-line bg-cn-p-card p-4 text-right transition-colors duration-150 hover:border-cn-p-ink min-[40rem]:col-start-2"
          >
            <span className="min-w-0">
              <span className="block text-xs font-semibold tracking-[0.06em] text-cn-p-muted uppercase">
                Next
              </span>
              <span className="mt-0.5 block truncate text-sm font-bold text-cn-p-ink">
                {next.title}
              </span>
            </span>
            <ArrowRight
              aria-hidden="true"
              className="h-4 w-4 flex-none text-cn-p-muted"
            />
          </button>
        )}
      </nav>
    </article>
  );
}
