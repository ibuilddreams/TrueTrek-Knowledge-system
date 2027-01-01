"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Check, ListChecks, Loader2 } from "lucide-react";
import Loader from "@/components/ui/Loader";
import { getModuleRecap, markModuleRecapReviewed } from "@/services/modulesService";
import { toastError, toastSuccess } from "@/lib/toast";
import { getApiErrorMessage } from "@/lib/apiErrors";
import TextLessonViewer from "../course-detail/TextLessonViewer";
import { PortalButton, PortalEmpty, PortalPill, PortalSectionLabel } from "../shell/PortalUI";

// The module recap: every lesson of the module in one place, and the cheat
// sheet drawn out of them (`modules/recap.py`).
//
// It sits in the curriculum rail directly above the module's assignment,
// because that is when a student needs the whole module in front of them
// rather than one lesson at a time — and it is where the retake gate sends
// somebody who has spent a cycle of quiz attempts
// (`progress.services.get_quiz_retake_gate`).
//
// Nothing here is authored twice and nothing is written by a model: what is
// on this page is the lessons' own words.

/** One lesson's entry in the summary: what it was, and what it said. */
function RecapLesson({ lesson, position }) {
  const hasContent = Boolean(lesson.content_data);
  return (
    <section className="border-t border-cn-p-line pt-5 first:border-t-0 first:pt-0">
      <div className="mb-1 flex flex-wrap items-center gap-2">
        <span className="text-[13px] font-semibold text-cn-p-ink-2 tabular-nums">
          {String(position).padStart(2, "0")}
        </span>
        <h3 className="text-[19px] font-bold text-cn-p-ink">{lesson.title}</h3>
      </div>

      {lesson.description && (
        <p className="mb-2 text-base leading-[1.7] text-cn-p-ink-2">{lesson.description}</p>
      )}

      {hasContent ? (
        <TextLessonViewer lesson={lesson} />
      ) : (
        // A video lesson with no notes written yet. Said plainly rather than
        // left as a gap, so a student can tell the difference between "there
        // is nothing here" and "the page failed to load".
        <p className="text-sm text-cn-p-ink-2">
          Nothing written for this lesson — open it in the curriculum to watch it again.
        </p>
      )}
    </section>
  );
}

/** The cheat sheet: the headings, bullets and callouts of every lesson. */
function CheatSheet({ groups }) {
  return (
    <div className="rounded-cn-p border border-cn-p-line bg-cn-p-page p-5">
      <PortalSectionLabel size="lg" className="flex items-center gap-1.5 px-0 pt-0">
        <ListChecks aria-hidden="true" className="h-3.5 w-3.5" />
        Cheat sheet
      </PortalSectionLabel>
      <p className="mt-1 mb-3 text-[13px] text-cn-p-ink-2">
        Every key line from this module&apos;s lessons, in the order they were taught.
      </p>
      <div className="flex flex-col gap-4">
        {groups.map((group) => (
          <div key={group.lesson_id}>
            <b className="text-sm font-bold text-cn-p-ink">{group.lesson_title}</b>
            <ul className="mt-1 flex list-disc flex-col gap-1 pl-[22px] text-base leading-[1.6] text-[#1F2937]">
              {group.points.map((point, index) => (
                <li key={`${group.lesson_id}-${index}`}>{point}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function ModuleRecapPanel({
  moduleId,
  moduleIndex,
  moduleTitle,
  canInteract,
}) {
  const queryClient = useQueryClient();

  const { data: recap, isLoading, isError } = useQuery({
    queryKey: ["moduleRecap", moduleId],
    queryFn: async () => {
      const response = await getModuleRecap(moduleId);
      return response?.data || null;
    },
    enabled: Boolean(moduleId),
  });

  const reviewMutation = useMutation({
    mutationFn: () => markModuleRecapReviewed(moduleId),
    onSuccess: (response) => {
      toastSuccess(response?.message || "Marked as read.");
      // The recap's own row carries the new timestamp, and the quiz lists
      // carry the gate that reads it — both have to be asked again or the
      // student is left looking at a Retake button the server has just
      // re-opened.
      queryClient.invalidateQueries({ queryKey: ["moduleRecap", moduleId] });
      queryClient.invalidateQueries({ queryKey: ["studentQuizzes"] });
    },
    onError: (error) => {
      toastError(getApiErrorMessage(error, "Couldn't mark the recap as read."));
    },
  });

  if (isLoading) {
    return (
      <div className="flex min-h-[30vh] items-center justify-center" aria-busy="true">
        <Loader fullScreen={false} tone="portal" label="Loading the recap..." />
      </div>
    );
  }

  if (isError || !recap) {
    return (
      <PortalEmpty
        icon={BookOpen}
        title="Recap unavailable"
        text="We couldn't load this module's recap just now. Try again in a moment."
      />
    );
  }

  const lessons = recap.lessons || [];
  const cheatSheet = recap.cheat_sheet || [];
  const isReviewed = Boolean(recap.reviewed_at);

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center gap-2">
        <PortalPill tone="blue">Recap</PortalPill>
        {moduleTitle && (
          <span className="text-[13px] text-cn-p-ink-2">
            Module {Number(moduleIndex ?? 0) + 1}: {moduleTitle}
          </span>
        )}
      </div>

      <div>
        <h2 className="text-[30px] leading-[1.2] font-bold tracking-[-0.015em] text-cn-p-ink">
          Everything in this module
        </h2>
        <p className="mt-2 text-lg text-cn-p-ink-2">
          Every lesson summarized in one place, with the cheat sheet underneath. Read
          this before the assignment — and again before a retake.
        </p>
      </div>

      {cheatSheet.length > 0 && <CheatSheet groups={cheatSheet} />}

      {lessons.length === 0 ? (
        <PortalEmpty
          icon={BookOpen}
          title="No lessons yet"
          text="This module has no lessons in it, so there is nothing to recap."
        />
      ) : (
        <div className="flex flex-col gap-5">
          {lessons.map((lesson, index) => (
            <RecapLesson key={lesson.id} lesson={lesson} position={index + 1} />
          ))}
        </div>
      )}

      {/* Self-attested, exactly as marking a lesson complete is: there is no
          measuring reading, and a gate the student cannot clear themselves
          would be a dead end rather than a revision step. */}
      <div className="flex flex-wrap items-center gap-3 border-t border-cn-p-line pt-5">
        {isReviewed ? (
          <PortalPill tone="ok">
            <Check aria-hidden="true" className="h-3.5 w-3.5" />
            Marked as read
          </PortalPill>
        ) : null}
        <PortalButton
          variant={isReviewed ? "sec" : "pri"}
          onClick={() => reviewMutation.mutate()}
          disabled={!canInteract || reviewMutation.isPending}
        >
          {reviewMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
          {isReviewed ? "I've read it again" : "I've read this"}
        </PortalButton>
        <span className="text-[13px] text-cn-p-ink-2">
          Reading this is what opens another set of quiz attempts.
        </span>
      </div>
    </div>
  );
}
