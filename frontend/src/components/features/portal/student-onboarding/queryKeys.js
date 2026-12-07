/**
 * The three TanStack Query keys this feature shares.
 *
 * They live in their own module rather than beside the components that first
 * used them so that the portal's status banner can read the gate's query
 * without importing a screen it never renders — and so a cache invalidation
 * written in one place can't drift from the query it is meant to refresh.
 * `teacher-onboarding`'s and `advisor-onboarding`'s own `queryKeys.js` are the
 * files this mirrors.
 */

/** The small payload the portal gates on: `/student-onboarding/status/`. */
export const STUDENT_ONBOARDING_STATUS_QUERY_KEY = ["student-onboarding", "status"];

/** The applicant's full application: `/student-onboarding/me/`. */
export const STUDENT_APPLICATION_QUERY_KEY = ["student-onboarding", "me"];

/**
 * The pathways and grade levels the form is built from.
 *
 * Its own key because it is shared data rather than this applicant's: the
 * school step and the goals step read the same cached answer from one
 * request.
 */
export const STUDENT_ONBOARDING_OPTIONS_QUERY_KEY = ["student-onboarding", "options"];
