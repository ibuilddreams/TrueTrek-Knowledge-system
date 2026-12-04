"use client";

import { useCallback, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { LayoutGrid } from "lucide-react";
import {
  ADMIN_DOC_ARTICLE_COUNT,
  getAdminDocArticle,
  searchAdminDocs,
} from "@/data/adminDocs";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import SearchBar from "@/components/ui/SearchBar";
import DocsArticleView from "@/components/features/admin/docs/DocsArticleView";
import DocsHome from "@/components/features/admin/docs/DocsHome";
import DocsNavRail from "@/components/features/admin/docs/DocsNavRail";
import DocsSearchResults from "@/components/features/admin/docs/DocsSearchResults";
import {
  PortalButton,
  PortalPageHead,
} from "@/components/features/portal/shell/PortalUI";

/**
 * The Documentation Library — a step-by-step guide to every screen in the
 * admin portal.
 *
 * It reads nothing from the API: the content is authored in
 * `data/adminDocs.js`, so there is no loading state, no error state and
 * nothing to go stale between a reader and the instructions they came for.
 *
 * Which guide is open lives in the URL (`?doc=<id>`) rather than in React
 * state, following `ProgressTab`'s pattern — so a guide can be bookmarked or
 * pasted to a colleague, and the browser's back button steps between the
 * guides somebody has read rather than leaving the portal.
 */
export default function DocumentationTab() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const activeId = searchParams.get("doc");
  const activeArticle = activeId ? getAdminDocArticle(activeId) : null;

  const [searchInput, setSearchInput] = useState("");
  const debouncedSearch = useDebouncedValue(searchInput, 250);
  const query = debouncedSearch.trim();

  const results = useMemo(
    () => (query ? searchAdminDocs(query) : []),
    [query],
  );

  const setArticle = useCallback(
    (id) => {
      const params = new URLSearchParams(searchParams.toString());
      if (id) params.set("doc", id);
      else params.delete("doc");
      const next = params.toString();
      router.replace(next ? `${pathname}?${next}` : pathname, { scroll: false });
    },
    [pathname, router, searchParams],
  );

  // Opening a guide clears the search box: the results it came from would
  // otherwise sit above the guide claiming to describe what is on screen.
  const handleSelect = useCallback(
    (id) => {
      setSearchInput("");
      setArticle(id);
    },
    [setArticle],
  );

  const handleHome = useCallback(() => {
    setSearchInput("");
    setArticle(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [setArticle]);

  // A `?doc=` naming a guide that no longer exists falls back to the library
  // itself rather than an empty pane — an old bookmark should still land
  // somewhere useful.
  const isSearching = query.length > 0;
  const showArticle = Boolean(activeArticle) && !isSearching;

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Documentation library"
        subtitle={`Step-by-step instructions for every module on the admin side — ${ADMIN_DOC_ARTICLE_COUNT} guides, written for the screens as they are today.`}
      >
        {(showArticle || isSearching) && (
          <PortalButton variant="sec" size="md" onClick={handleHome}>
            <LayoutGrid aria-hidden="true" className="h-4 w-4" />
            All guides
          </PortalButton>
        )}
      </PortalPageHead>

      <div className="rounded-cn-p border border-cn-p-line bg-cn-p-card p-4">
        <SearchBar
          tone="cobalt"
          size="lg"
          className="w-full min-[48rem]:max-w-md"
          value={searchInput}
          onChange={setSearchInput}
          placeholder="Search the guides — a screen, a task, a word on the form..."
        />
      </div>

      <div className="grid items-start gap-6 min-[72rem]:grid-cols-[264px_minmax(0,1fr)]">
        <DocsNavRail
          activeId={showArticle ? activeArticle.id : null}
          activeCategoryId={showArticle ? activeArticle.categoryId : null}
          onSelect={handleSelect}
        />

        <div className="min-w-0">
          {isSearching ? (
            <DocsSearchResults
              query={query}
              results={results}
              onSelect={handleSelect}
            />
          ) : showArticle ? (
            <DocsArticleView
              article={activeArticle}
              onSelect={handleSelect}
              onHome={handleHome}
            />
          ) : (
            <DocsHome onSelect={handleSelect} />
          )}
        </div>
      </div>
    </div>
  );
}
