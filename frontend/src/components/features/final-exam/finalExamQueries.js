/**
 * The one TanStack Query key for a course's final exam.
 *
 * Written down once because four things invalidate it — the form modal on
 * save, the panel on publish and on delete, and both portals' course-content
 * screens — and a key spelled differently in any one of them is a screen that
 * silently stops refreshing.
 */
export function finalExamQueryKey(courseId) {
  return ["final-exam", Number(courseId)];
}
