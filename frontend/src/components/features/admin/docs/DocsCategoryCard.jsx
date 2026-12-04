"use client";

import { ChevronRight } from "lucide-react";

/** One section of the library on the landing grid, with every guide it holds. */
export default function DocsCategoryCard({ category, onSelect }) {
  const CategoryIcon = category.icon;
  const count = category.articles.length;

  return (
    <section className="flex flex-col rounded-cn-p border border-cn-p-line bg-cn-p-card p-5 transition-[border-color,box-shadow] duration-150 hover:border-cn-p-line-2 hover:shadow-cn-p">
      <div className="flex items-start gap-3.5">
        <span
          aria-hidden="true"
          className="grid h-11 w-11 flex-none place-items-center rounded-xl bg-cn-p-soft text-cn-p-soft-ink"
        >
          <CategoryIcon className="h-[22px] w-[22px]" strokeWidth={1.9} />
        </span>
        <div className="min-w-0 flex-1">
          <h3 className="text-base font-bold tracking-[-0.01em] text-cn-p-ink">
            {category.title}
          </h3>
          <p className="mt-1 text-[13px] leading-[1.6] text-cn-p-ink-2">
            {category.description}
          </p>
        </div>
      </div>

      <ul className="mt-4 flex flex-col gap-0.5 border-t border-cn-p-line pt-3">
        {category.articles.map((article) => (
          <li key={article.id}>
            <button
              type="button"
              onClick={() => onSelect(article.id)}
              className="group flex w-full items-center gap-2 rounded-cn-p-sm px-2.5 py-2 text-left transition-colors duration-150 hover:bg-cn-p-page"
            >
              <span className="min-w-0 flex-1 truncate text-[13px] font-semibold text-cn-p-ink-2 group-hover:text-cn-p-accent">
                {article.title}
              </span>
              <ChevronRight
                aria-hidden="true"
                className="h-4 w-4 flex-none text-cn-p-muted transition-transform duration-150 group-hover:translate-x-0.5 group-hover:text-cn-p-accent"
              />
            </button>
          </li>
        ))}
      </ul>

      <p className="mt-3 border-t border-cn-p-line pt-3 text-xs font-semibold tracking-[0.06em] text-cn-p-muted uppercase">
        {count} {count === 1 ? "guide" : "guides"}
      </p>
    </section>
  );
}
