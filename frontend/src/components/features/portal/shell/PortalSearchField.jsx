"use client";

import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { BookOpen, Clock3, Search, X } from "lucide-react";
import { AUTH_ROLES } from "@/constants/auth";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import {
  getPortalRecentSearches,
  pushPortalRecentSearch,
  removePortalRecentSearch,
} from "@/lib/portalRecentSearches";
import { getCourses } from "@/services/coursesService";
import { getStudentEnrollments } from "@/services/studentCoursesService";
import { getTeacherAssignedCourses } from "@/services/teacherCoursesService";
import { portalHref, portalNavGroups } from "./portalNav";

const MAX_PAGE_MATCHES = 6;
const MAX_COURSE_MATCHES = 6;

/**
 * Deep-link into the courses screen the way each portal already opens one:
 * student `?course=`, teacher/admin `?courseId=`.
 */
function courseHref(role, courseId) {
  const base = portalHref(role, "courses");
  if (role === AUTH_ROLES.STUDENT) return `${base}?course=${courseId}`;
  return `${base}?courseId=${courseId}`;
}

async function searchPortalCourses(role, query) {
  const needle = query.trim().toLowerCase();
  if (!needle) return [];

  if (role === AUTH_ROLES.STUDENT) {
    const response = await getStudentEnrollments({ page: 1, pageSize: 100 });
    const enrollments = response?.data?.results || [];
    return enrollments
      .map((enrollment) => enrollment?.course)
      .filter((course) => {
        if (!course?.id || !course?.title) return false;
        const haystack = `${course.title} ${course.code || ""} ${
          course.category?.name || ""
        }`.toLowerCase();
        return haystack.includes(needle);
      })
      .slice(0, MAX_COURSE_MATCHES)
      .map((course) => ({
        id: course.id,
        title: course.title,
      }));
  }

  if (role === AUTH_ROLES.FACULTY) {
    const response = await getTeacherAssignedCourses({ search: query.trim() });
    const courses = response?.data?.courses || [];
    return courses
      .filter((course) => course?.id && course?.title)
      .slice(0, MAX_COURSE_MATCHES)
      .map((course) => ({ id: course.id, title: course.title }));
  }

  if (role === AUTH_ROLES.ADMIN) {
    const response = await getCourses({ search: query.trim(), pageSize: 20 });
    const courses = response?.data?.results || [];
    return courses
      .filter((course) => course?.id && course?.title)
      .slice(0, MAX_COURSE_MATCHES)
      .map((course) => ({ id: course.id, title: course.title }));
  }

  return [];
}

/**
 * The portal topbar search: a YouTube-style popunder under the field.
 *
 * Empty + focused → recent searches from this role's local history.
 * Typing → courses from the APIs each portal already uses, plus sidebar pages
 * whose label/title match (`portalNavGroups` — same list as the rail).
 */
export default function PortalSearchField({
  role,
  user,
  lockedSlugs = [],
  placeholder = "Search courses, lessons, people",
  onSearch,
}) {
  const router = useRouter();
  const listboxId = useId();
  const containerRef = useRef(null);
  const inputRef = useRef(null);

  const [query, setQuery] = useState("");
  const [isOpen, setIsOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [recent, setRecent] = useState([]);
  const debouncedQuery = useDebouncedValue(query, 300);

  const locked = useMemo(
    () => new Set(Array.isArray(lockedSlugs) ? lockedSlugs : []),
    [lockedSlugs],
  );
  const canSearchCourses = !locked.has("courses");

  const navItems = useMemo(
    () =>
      portalNavGroups(role, user)
        .flatMap((group) => group.items)
        .filter((item) => !locked.has(item.slug)),
    [role, user, locked],
  );

  const pageMatches = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return [];

    const scored = navItems
      .map((item) => {
        const label = String(item.label || "").toLowerCase();
        const title = String(item.title || "").toLowerCase();
        const slug = String(item.slug || "").toLowerCase();
        const haystack = `${label} ${title} ${slug}`;
        if (!haystack.includes(needle)) return null;
        const starts =
          label.startsWith(needle) ||
          title.startsWith(needle) ||
          slug.startsWith(needle);
        return { item, rank: starts ? 0 : 1 };
      })
      .filter(Boolean)
      .sort((a, b) => a.rank - b.rank || a.item.label.localeCompare(b.item.label));

    return scored.slice(0, MAX_PAGE_MATCHES).map((entry) => entry.item);
  }, [navItems, query]);

  const { data: courseMatches = [], isFetching: isFetchingCourses } = useQuery({
    queryKey: ["portalTopbarCourses", role, debouncedQuery.trim()],
    queryFn: () => searchPortalCourses(role, debouncedQuery),
    enabled:
      canSearchCourses &&
      Boolean(role) &&
      debouncedQuery.trim().length > 0 &&
      isOpen,
    staleTime: 30_000,
  });

  const showingRecent = query.trim().length === 0;
  const rows = useMemo(() => {
    if (showingRecent) {
      return recent.map((text) => ({ kind: "recent", text }));
    }
    return [
      ...courseMatches.map((course) => ({ kind: "course", course })),
      ...pageMatches.map((item) => ({ kind: "page", item })),
    ];
  }, [showingRecent, recent, courseMatches, pageMatches]);

  const refreshRecent = useCallback(() => {
    setRecent(getPortalRecentSearches(role));
  }, [role]);

  useEffect(() => {
    refreshRecent();
  }, [refreshRecent]);

  const close = useCallback(() => {
    setIsOpen(false);
    setActiveIndex(-1);
  }, []);

  useEffect(() => {
    if (!isOpen) return undefined;
    const onMouseDown = (event) => {
      if (containerRef.current?.contains(event.target)) return;
      close();
    };
    document.addEventListener("mousedown", onMouseDown);
    return () => document.removeEventListener("mousedown", onMouseDown);
  }, [isOpen, close]);

  const openIfUseful = (nextQuery = query) => {
    const hasRecent = getPortalRecentSearches(role).length > 0;
    const trimmed = nextQuery.trim();
    if (trimmed.length === 0) {
      setIsOpen(hasRecent);
      return;
    }
    setIsOpen(true);
  };

  const handleChange = (value) => {
    setQuery(value);
    onSearch?.(value);
    setActiveIndex(-1);
    openIfUseful(value);
  };

  const remember = (text) => {
    setRecent(pushPortalRecentSearch(role, text));
  };

  const goToPage = (item) => {
    if (!item?.slug) return;
    remember(item.label || item.title || item.slug);
    close();
    setQuery("");
    onSearch?.("");
    router.push(portalHref(role, item.slug));
  };

  const goToCourse = (course) => {
    if (!course?.id) return;
    remember(course.title);
    close();
    setQuery("");
    onSearch?.("");
    router.push(courseHref(role, course.id));
  };

  const applyRecent = (text) => {
    setQuery(text);
    onSearch?.(text);
    setActiveIndex(-1);
    setIsOpen(true);
    inputRef.current?.focus();
  };

  const forgetRecent = (event, text) => {
    event.preventDefault();
    event.stopPropagation();
    setRecent(removePortalRecentSearch(role, text));
  };

  const activateRow = (row) => {
    if (!row) return;
    if (row.kind === "recent") applyRecent(row.text);
    else if (row.kind === "course") goToCourse(row.course);
    else goToPage(row.item);
  };

  const handleKeyDown = (event) => {
    if (event.key === "Escape") {
      if (isOpen) {
        event.stopPropagation();
        close();
      }
      return;
    }

    if (event.key === "ArrowDown") {
      if (rows.length === 0) return;
      event.preventDefault();
      setIsOpen(true);
      setActiveIndex((index) => (index + 1) % rows.length);
      return;
    }

    if (event.key === "ArrowUp") {
      if (rows.length === 0) return;
      event.preventDefault();
      setIsOpen(true);
      setActiveIndex((index) => (index <= 0 ? rows.length - 1 : index - 1));
      return;
    }

    if (event.key === "Enter") {
      if (isOpen && activeIndex >= 0 && rows[activeIndex]) {
        event.preventDefault();
        activateRow(rows[activeIndex]);
        return;
      }
      if (courseMatches[0]) {
        event.preventDefault();
        goToCourse(courseMatches[0]);
        return;
      }
      if (pageMatches[0]) {
        event.preventDefault();
        goToPage(pageMatches[0]);
      }
    }
  };

  const waitingOnCourses =
    canSearchCourses &&
    query.trim().length > 0 &&
    (query.trim() !== debouncedQuery.trim() || isFetchingCourses);

  const showEmpty =
    isOpen &&
    !showingRecent &&
    query.trim().length > 0 &&
    rows.length === 0 &&
    !waitingOnCourses;

  return (
    <div ref={containerRef} className="relative ml-auto max-[60rem]:hidden">
      <label className="flex h-11 w-[300px] items-center gap-2.5 rounded-cn-p-sm border border-cn-p-line-2 bg-cn-p-card px-3.5 text-cn-p-ink-2 focus-within:outline-2 focus-within:outline-offset-1 focus-within:outline-cn-p-accent">
        <Search className="h-[18px] w-[18px] flex-none" aria-hidden="true" />
        <input
          ref={inputRef}
          type="search"
          role="combobox"
          aria-expanded={isOpen}
          aria-controls={listboxId}
          aria-autocomplete="list"
          aria-activedescendant={
            activeIndex >= 0 ? `${listboxId}-option-${activeIndex}` : undefined
          }
          placeholder={placeholder}
          aria-label="Search"
          value={query}
          onChange={(event) => handleChange(event.target.value)}
          onFocus={() => {
            refreshRecent();
            openIfUseful(query);
          }}
          onKeyDown={handleKeyDown}
          className="w-full border-0 bg-transparent text-sm text-cn-p-ink outline-none"
          autoComplete="off"
        />
      </label>

      {isOpen && (rows.length > 0 || showEmpty || waitingOnCourses) ? (
        <div
          id={listboxId}
          role="listbox"
          className="absolute top-[calc(100%+6px)] right-0 left-0 z-30 overflow-hidden rounded-cn-p-sm border border-cn-p-line bg-cn-p-card shadow-cn-p"
        >
          {showingRecent && rows.length > 0 ? (
            <p className="border-b border-cn-p-line px-3.5 py-2 text-[11px] font-semibold tracking-wide text-cn-p-ink-2 uppercase">
              Recent searches
            </p>
          ) : null}

          {showEmpty ? (
            <p className="px-3.5 py-3 text-sm text-cn-p-ink-2">
              No courses or pages match &ldquo;{query.trim()}&rdquo;.
            </p>
          ) : waitingOnCourses && rows.length === 0 ? (
            <p className="px-3.5 py-3 text-sm text-cn-p-ink-2">Searching…</p>
          ) : (
            <ul className="max-h-72 overflow-y-auto py-1">
              {rows.map((row, index) => {
                const isActive = index === activeIndex;
                const prevKind = index > 0 ? rows[index - 1].kind : null;
                const showCoursesHeading =
                  row.kind === "course" && prevKind !== "course";
                const showPagesHeading =
                  row.kind === "page" && prevKind !== "page";

                return (
                  <li key={`${row.kind}-${row.course?.id || row.item?.slug || row.text}-${index}`}>
                    {showCoursesHeading ? (
                      <p className="border-b border-cn-p-line px-3.5 py-2 text-[11px] font-semibold tracking-wide text-cn-p-ink-2 uppercase">
                        Courses
                      </p>
                    ) : null}
                    {showPagesHeading ? (
                      <p className="border-b border-cn-p-line px-3.5 py-2 text-[11px] font-semibold tracking-wide text-cn-p-ink-2 uppercase">
                        Pages
                      </p>
                    ) : null}

                    {row.kind === "recent" ? (
                      <div
                        id={`${listboxId}-option-${index}`}
                        role="option"
                        aria-selected={isActive}
                        className={`flex items-center gap-2 px-2 ${
                          isActive ? "bg-cn-p-page" : ""
                        }`}
                      >
                        <button
                          type="button"
                          onMouseEnter={() => setActiveIndex(index)}
                          onClick={() => applyRecent(row.text)}
                          className="flex min-w-0 flex-1 items-center gap-2.5 rounded-cn-p-sm px-1.5 py-2 text-left text-sm text-cn-p-ink"
                        >
                          <Clock3
                            aria-hidden="true"
                            className="h-4 w-4 shrink-0 text-cn-p-muted"
                          />
                          <span className="truncate">{row.text}</span>
                        </button>
                        <button
                          type="button"
                          aria-label={`Remove ${row.text} from recent searches`}
                          onClick={(event) => forgetRecent(event, row.text)}
                          className="grid h-7 w-7 shrink-0 place-items-center rounded-cn-p-sm text-cn-p-muted transition-colors hover:bg-cn-p-page hover:text-cn-p-ink"
                        >
                          <X className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    ) : row.kind === "course" ? (
                      <button
                        type="button"
                        id={`${listboxId}-option-${index}`}
                        role="option"
                        aria-selected={isActive}
                        onMouseEnter={() => setActiveIndex(index)}
                        onClick={() => goToCourse(row.course)}
                        className={`flex w-full items-center gap-2.5 px-3.5 py-2.5 text-left text-sm text-cn-p-ink transition-colors ${
                          isActive ? "bg-cn-p-page" : "hover:bg-cn-p-page"
                        }`}
                      >
                        <BookOpen
                          aria-hidden="true"
                          className="h-4 w-4 shrink-0 text-cn-p-muted"
                        />
                        <span className="min-w-0 truncate font-medium">
                          {row.course.title}
                        </span>
                      </button>
                    ) : (
                      <button
                        type="button"
                        id={`${listboxId}-option-${index}`}
                        role="option"
                        aria-selected={isActive}
                        onMouseEnter={() => setActiveIndex(index)}
                        onClick={() => goToPage(row.item)}
                        className={`flex w-full items-center gap-2.5 px-3.5 py-2.5 text-left text-sm text-cn-p-ink transition-colors ${
                          isActive ? "bg-cn-p-page" : "hover:bg-cn-p-page"
                        }`}
                      >
                        {(() => {
                          const Icon = row.item.icon || Search;
                          return (
                            <Icon
                              aria-hidden="true"
                              className="h-4 w-4 shrink-0 text-cn-p-muted"
                            />
                          );
                        })()}
                        <span className="min-w-0 truncate font-medium">
                          {row.item.label}
                        </span>
                      </button>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      ) : null}
    </div>
  );
}
