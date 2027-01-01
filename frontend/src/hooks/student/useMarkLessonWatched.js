"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { markLessonVideoWatched } from "@/services/lessonsService";

/**
 * Records that a lesson's video was watched through, which opens the next
 * lesson in the module (`progress.services.lesson_lock_map`).
 *
 * **It says nothing to the student, on success or on failure.** This fires
 * by itself while somebody is watching a video: a toast over the player
 * would be noise for something they did not ask for, and an error toast
 * would be worse — the recording failing is not their problem to act on,
 * and the next lesson simply stays shut until the video is played again.
 * That is also why it is not `useCompleteLesson`, which is a button a
 * student presses and therefore answers.
 */
export function useMarkLessonWatched(courseId) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (lessonId) => markLessonVideoWatched(lessonId),
    // Retried, unlike most mutations here: nobody pressed anything, so a
    // blip would silently cost the student the lesson they just watched and
    // leave the next one locked with no way to see why. The endpoint is
    // idempotent, so asking twice is free.
    retry: 2,
    onSuccess: () => {
      // Watching a video lesson completes it, so this refreshes everything
      // completing one does — the lock and the tick in the rail, the
      // enrolment's progress figures, and the quiz gates that read them.
      queryClient.invalidateQueries({ queryKey: ["studentEnrolledCourseDetail", courseId] });
      queryClient.invalidateQueries({ queryKey: ["studentEnrollments"] });
      queryClient.invalidateQueries({ queryKey: ["studentQuizzes"] });
      queryClient.invalidateQueries({ queryKey: ["studentLessons"] });
    },
  });
}
