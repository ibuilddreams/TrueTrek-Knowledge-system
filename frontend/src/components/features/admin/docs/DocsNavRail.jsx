"use client";

import { useEffect, useState } from "react";
import { ChevronDown, List } from "lucide-react";
import { ADMIN_DOC_CATEGORIES } from "@/data/adminDocs";

/**
 * The library's contents, as a rail beside whatever is being read.
 *
 * Several sections may be open at once, so a reader comparing two parts of
 * the portal is not forced to close one to see the other. Only the section
 * holding the open guide is expanded to begin with, because all eight at once
 * is a rail taller than any laptop screen — which is the state that makes
 * people stop using a contents list.
 *
 * Below 72rem the layout has no second column to put this in, so it stacks
 * above the guide — and an open contents list there is several screenfuls a
 * reader has to scroll past to reach the thing they just clicked. So on a
 * narrow viewport the whole rail is a disclosure, shut until it is asked for,
 * and picking a guide shuts it again. The markup order is unchanged, which is
 * what keeps the keyboard and the screen reader following the page.
 */
export default function DocsNavRail({ activeId, activeCategoryId, onSelect }) {
  const [isExpandedOnNarrow, setIsExpandedOnNarrow] = useState(false);
  const [openIds, setOpenIds] = useState(() =>
    activeCategoryId ? [activeCategoryId] : [ADMIN_DOC_CATEGORIES[0].id],
  );

  // Opening a guide from anywhere else — a related link, the search results,
  // the home grid — reveals it in the rail, so the reader can always see
  // where they are in the library rather than only what they are reading.
  useEffect(() => {
    if (!activeCategoryId) return;
    setOpenIds((previous) =>
      previous.includes(activeCategoryId)
        ? previous
        : [...previous, activeCategoryId],
    );
  }, [activeCategoryId]);

  const handleSelect = (id) => {
    setIsExpandedOnNarrow(false);
    onSelect(id);
  };

  const toggle = (id) =>
    setOpenIds((previous) =>
      previous.includes(id)
        ? previous.filter((entry) => entry !== id)
        : [...previous, id],
    );

  return (
    <nav
      aria-label="Documentation contents"
      className="cn-p-scroll rounded-cn-p border border-cn-p-line bg-cn-p-card p-2.5 min-[72rem]:sticky min-[72rem]:top-[92px] min-[72rem]:max-h-[calc(100vh-7.5rem)] min-[72rem]:overflow-y-auto"
    >
      <button
        type="button"
        onClick={() => setIsExpandedOnNarrow((previous) => !previous)}
        aria-expanded={isExpandedOnNarrow}
        aria-controls="docs-nav-sections"
        className="flex w-full items-center gap-2.5 rounded-cn-p-sm px-2.5 py-2.5 text-left text-cn-p-ink transition-colors duration-150 hover:bg-cn-p-page min-[72rem]:hidden"
      >
        <span
          aria-hidden="true"
          className="grid h-7 w-7 flex-none place-items-center rounded-lg bg-cn-p-soft text-cn-p-soft-ink"
        >
          <List className="h-4 w-4" strokeWidth={2} />
        </span>
        <span className="min-w-0 flex-1 text-[13px] font-bold">Contents</span>
        <ChevronDown
          aria-hidden="true"
          className={`h-4 w-4 flex-none text-cn-p-muted transition-transform duration-200 ${
            isExpandedOnNarrow ? "rotate-180" : ""
          }`}
        />
      </button>

      <div
        id="docs-nav-sections"
        className={`${isExpandedOnNarrow ? "mt-1 block" : "hidden"} min-[72rem]:mt-0 min-[72rem]:block`}
      >
        {ADMIN_DOC_CATEGORIES.map((category) => {
          const CategoryIcon = category.icon;
          const isOpen = openIds.includes(category.id);
          const holdsActive = category.id === activeCategoryId;
          const panelId = `docs-nav-${category.id}`;

          return (
            <div key={category.id} className="mb-0.5 last:mb-0">
              <button
                type="button"
                onClick={() => toggle(category.id)}
                aria-expanded={isOpen}
                aria-controls={panelId}
                className={`flex w-full items-center gap-2.5 rounded-cn-p-sm px-2.5 py-2.5 text-left transition-colors duration-150 ${
                  holdsActive
                    ? "text-cn-p-ink"
                    : "text-cn-p-ink-2 hover:bg-cn-p-page hover:text-cn-p-ink"
                }`}
              >
                <span
                  aria-hidden="true"
                  className={`grid h-7 w-7 flex-none place-items-center rounded-lg ${
                    holdsActive
                      ? "bg-cn-p-accent text-white"
                      : "bg-cn-p-soft text-cn-p-soft-ink"
                  }`}
                >
                  <CategoryIcon className="h-4 w-4" strokeWidth={2} />
                </span>
                <span className="min-w-0 flex-1 truncate text-[13px] font-bold">
                  {category.title}
                </span>
                <ChevronDown
                  aria-hidden="true"
                  className={`h-4 w-4 flex-none text-cn-p-muted transition-transform duration-200 ${
                    isOpen ? "rotate-180" : ""
                  }`}
                />
              </button>

              {isOpen && (
                <ul
                  id={panelId}
                  className="mt-0.5 mb-1.5 ml-[26px] flex flex-col gap-0.5 border-l border-cn-p-line pl-2"
                >
                  {category.articles.map((article) => {
                    const isActive = article.id === activeId;
                    return (
                      <li key={article.id}>
                        <button
                          type="button"
                          onClick={() => handleSelect(article.id)}
                          aria-current={isActive ? "page" : undefined}
                          className={`w-full rounded-cn-p-sm px-2.5 py-2 text-left text-[13px] leading-snug transition-colors duration-150 ${
                            isActive
                              ? "bg-cn-p-soft font-bold text-cn-p-soft-ink"
                              : "font-medium text-cn-p-ink-2 hover:bg-cn-p-page hover:text-cn-p-ink"
                          }`}
                        >
                          {article.title}
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          );
        })}
      </div>
    </nav>
  );
}
