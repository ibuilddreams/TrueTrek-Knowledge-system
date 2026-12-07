"use client";

import { useQuery } from "@tanstack/react-query";
import { getStudentOnboardingOptions } from "@/services/studentOnboardingService";
import { STUDENT_ONBOARDING_OPTIONS_QUERY_KEY } from "@/components/features/portal/student-onboarding/queryKeys";

/**
 * The two lists a student application's form is built from: the pathways an
 * applicant may say they are here for, and the grade levels they may be at.
 *
 * Both are derived server-side from live data
 * (`student_onboarding/options.py`) rather than held in
 * `constants/studentOnboarding.js`, because a pathway the client publishes has
 * to become applicable without a frontend release and a grade a student names
 * has to be the same integer `courses/grades.py` uses. A second copy in the
 * browser would be the one that fell behind.
 *
 * A hook rather than a `useQuery` in each step because two steps read it — the
 * school step wants the grades and the goals step the pathways — and they are
 * one request, shared by key. The copy of the rule that says how long it stays
 * fresh belongs in one place too.
 *
 * **A failed fetch is reported, never swallowed into an empty list.** Either
 * select would otherwise look like a list with nothing in it, leaving an
 * applicant with no way to finish the step and no idea why, so both steps
 * render the refusal and a retry.
 */
export function useStudentOnboardingOptions() {
  const query = useQuery({
    queryKey: STUDENT_ONBOARDING_OPTIONS_QUERY_KEY,
    queryFn: async () => (await getStudentOnboardingOptions())?.data,
    // The catalog changes rarely and this answer is the same for everybody,
    // so it is not worth re-fetching between steps.
    staleTime: 10 * 60 * 1000,
  });

  return {
    interests: query.data?.interests ?? [],
    grades: query.data?.grades ?? [],
    isLoading: query.isLoading,
    isError: query.isError,
    refetch: query.refetch,
  };
}

export default useStudentOnboardingOptions;
