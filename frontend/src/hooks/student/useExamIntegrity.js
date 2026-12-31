"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  acceptStudentExamConsent,
  getExamConditions,
  requestGuardianExamConsent,
} from "@/services/examIntegrityService";
import { getApiErrorMessage } from "@/lib/apiErrors";
import { toastError, toastSuccess } from "@/lib/toast";

/** The one key both halves of the consent gate read, so they cannot disagree. */
export const examConditionsKey = (quizId) => ["examConditions", quizId];

/**
 * What this quiz asks of the room, and what this student still has to do.
 *
 * Answered by the same server function the attempt gate refuses with, so
 * the screen can never offer a Start the server is about to reject — the
 * rule the student application's checklist already follows.
 */
export function useExamConditions(quizId, { enabled = true } = {}) {
  return useQuery({
    queryKey: examConditionsKey(quizId),
    queryFn: async () => {
      const response = await getExamConditions(quizId);
      return response?.data || null;
    },
    enabled: Boolean(quizId) && enabled,
  });
}

export function useAcceptExamConsent(quizId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => acceptStudentExamConsent(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: examConditionsKey(quizId) });
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to record your agreement."));
    },
  });
}

/**
 * Asks us to email the adult on this student's application.
 *
 * The success toast names the *action*, not the outcome — the parent still
 * has to open it, and a message reading "approved" over an email nobody has
 * read yet would be a promise this cannot keep.
 */
export function useRequestGuardianConsent(quizId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => requestGuardianExamConsent(quizId),
    onSuccess: (response) => {
      toastSuccess(response?.message || "We've emailed your parent or guardian.");
      queryClient.invalidateQueries({ queryKey: examConditionsKey(quizId) });
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Unable to send that email."));
    },
  });
}
