/**
 * The three TanStack Query keys this feature shares.
 *
 * They live in their own module rather than beside the components that first
 * used them so that the portal's status banner can read the gate's query
 * without importing a screen it never renders — and so a cache invalidation
 * written in one place can't drift from the query it is meant to refresh.
 * `teacher-onboarding`'s own `queryKeys.js` is the file this mirrors.
 */

/** The small payload the portal gates on: `/advisor-onboarding/status/`. */
export const ADVISOR_ONBOARDING_STATUS_QUERY_KEY = ["advisor-onboarding", "status"];

/** The applicant's full application: `/advisor-onboarding/me/`. */
export const ADVISOR_APPLICATION_QUERY_KEY = ["advisor-onboarding", "me"];

/**
 * The advisory specialities, served from the live council roster.
 *
 * Its own key because it is shared data rather than this applicant's: the
 * wizard's speciality step and anything else that lists the council's seats
 * read the same cached answer.
 */
export const ADVISORY_CATEGORIES_QUERY_KEY = ["advisor-onboarding", "categories"];
