"use client";

import { useEffect, useRef, useState } from "react";
import { Check, ChevronLeft, ChevronRight, Clock, FileQuestion, Lock } from "lucide-react";
import VideoLessonPlayer from "../course-detail/VideoLessonPlayer";
import DocumentLessonViewer from "../course-detail/DocumentLessonViewer";
import ImageLessonViewer from "../course-detail/ImageLessonViewer";
import TextLessonViewer from "../course-detail/TextLessonViewer";
import LessonNotes from "../course-detail/LessonNotes";
import LessonCompleteButton from "../course-detail/LessonCompleteButton";
import { PortalButton, PortalPill } from "../shell/PortalUI";
import { completesByWatching, hasLessonNotes } from "@/lib/curriculumMeta";
import { LESSON_WATCHED_RATIO } from "@/constants/lessons";
import { useMarkLessonWatched } from "@/hooks/student/useMarkLessonWatched";
import { toastSuccess } from "@/lib/toast";
import NextLessonCountdown from "./NextLessonCountdown";

const WATCHED_PERCENT = Math.round(LESSON_WATCHED_RATIO * 100);

//: How long the "up next" strip counts down before the next lesson opens.
//: Long enough to be read and stopped, short enough that somebody watching a
//: course straight through is not waiting on it.
const AUTO_ADVANCE_SECONDS = 5;

function LessonContent({ lesson, onWatched, onEnded, belowVideo }) {
  switch (lesson.content_type) {
    case "VIDEO":
      // A video lesson is a video *and*, where one was authored, the lesson
      // written out underneath it — so a student can read what they just
      // watched, revise without scrubbing through the film, and follow the
      // lesson at all on a connection that will not carry video.
      return (
        <>
          <VideoLessonPlayer lesson={lesson} onWatched={onWatched} onEnded={onEnded} />
          {/* Directly under the player, above the notes: the notes run for
              screens, and a strip below them is one a student who has just
              finished the video would never see. */}
          {belowVideo}
          {hasLessonNotes(lesson) && <LessonNotes lesson={lesson} />}
        </>
      );
    case "PDF":
    case "DOCUMENT":
      return <DocumentLessonViewer lesson={lesson} />;
    case "IMAGE":
      return <ImageLessonViewer lesson={lesson} />;
    case "TEXT":
      return <TextLessonViewer lesson={lesson} />;
    default:
      return (
        <div className="rounded-cn-p border border-dashed border-cn-p-line bg-cn-p-page px-4 py-10 text-center">
          <FileQuestion className="mx-auto mb-2 h-6 w-6 text-cn-p-muted" />
          <p className="text-sm text-cn-p-ink-2">
            This lesson&apos;s content type isn&apos;t supported for in-app viewing yet.
          </p>
        </div>
      );
  }
}

export default function LessonPlayerPanel({
  lesson,
  moduleIndex,
  moduleTitle,
  courseId,
  canInteract,
  previousLesson,
  nextLesson,
  onSelectItem,
}) {
  const isCompleted = Boolean(lesson.is_completed);
  // Reported by the player a few seconds before the video ends, which is
  // what takes the padlock off the next lesson. Sent once per lesson here as
  // well as once per player mount, so remounting the same lesson does not
  // re-post it.
  const watchMutation = useMarkLessonWatched(courseId);
  const reportedRef = useRef(null);
  const [watchRecorded, setWatchRecorded] = useState(false);
  const [autoAdvanceIn, setAutoAdvanceIn] = useState(null);
  // The video finished. Kept because the two things that start the countdown
  // can arrive in either order: a student who watched the lesson through was
  // reported long before the end, while one who skipped to the end is
  // reported *at* it, and the report has a round trip to make.
  const hasEndedRef = useRef(false);

  function handleWatched() {
    if (reportedRef.current === lesson.id) return;
    reportedRef.current = lesson.id;
    watchMutation.mutate(lesson.id, {
      onSuccess: () => {
        setWatchRecorded(true);
        if (hasEndedRef.current && nextLesson) setAutoAdvanceIn(AUTO_ADVANCE_SECONDS);
        // Said out loud, because the thing that changed is in the rail on
        // the other side of the screen: a student who has just finished a
        // video should not have to go looking for what it opened.
        toastSuccess(
          nextLesson
            ? `Lesson complete — “${nextLesson.title}” is unlocked.`
            : "Lesson complete.",
        );
      },
    });
  }

  // The video reached its end. The watch was reported some seconds earlier,
  // so the next lesson is already open — move on to it, in the open.
  function handleEnded() {
    hasEndedRef.current = true;
    if (!nextLesson) return;
    // `watchRecorded` covers the moment before the refreshed course payload
    // has landed, where `is_locked` is still the answer from before the
    // watch. Where the report is still in flight — a student who skipped to
    // the end — the mutation's own success starts the countdown instead.
    if (isNextLocked && !watchRecorded) return;
    setAutoAdvanceIn(AUTO_ADVANCE_SECONDS);
  }

  useEffect(() => {
    if (autoAdvanceIn === null) return undefined;
    if (autoAdvanceIn <= 0) {
      onSelectItem("LESSON", nextLesson.id);
      return undefined;
    }
    const timer = setTimeout(() => setAutoAdvanceIn((left) => left - 1), 1000);
    return () => clearTimeout(timer);
  }, [autoAdvanceIn, nextLesson, onSelectItem]);

  // A locked lesson is never opened by the rail, so this only guards the
  // player's own Next button.
  const isNextLocked = Boolean(nextLesson?.is_locked) && !watchRecorded;
  // A video the player can measure completes itself; anything else keeps its
  // button, or a YouTube lesson would have no way to be finished at all.
  const autoCompletes = completesByWatching(lesson);

  return (
    <article>
      <div className="mb-3 flex flex-wrap items-center gap-3 text-[13px] text-cn-p-ink-2">
        <PortalPill tone="blue">Lesson</PortalPill>
        {moduleTitle && (
          <span>
            Module {Number(moduleIndex ?? 0) + 1}: {moduleTitle}
          </span>
        )}
        {lesson.duration_minutes ? (
          <span className="flex items-center gap-1.5">
            <Clock aria-hidden="true" className="h-3.5 w-3.5" />
            {lesson.duration_minutes} min
          </span>
        ) : null}
      </div>

      <h2 className="mb-2 text-[30px] leading-[1.2] font-bold tracking-[-0.015em] text-cn-p-ink">
        {lesson.title}
      </h2>

      {lesson.description ? (
        <p className="text-lg whitespace-pre-line text-cn-p-ink-2">{lesson.description}</p>
      ) : null}

      <div className="mt-6">
        <LessonContent
          lesson={lesson}
          onWatched={handleWatched}
          onEnded={handleEnded}
          belowVideo={
            autoAdvanceIn !== null && nextLesson ? (
              <NextLessonCountdown
                title={nextLesson.title}
                seconds={autoAdvanceIn}
                onGoNow={() => onSelectItem("LESSON", nextLesson.id)}
                onStay={() => setAutoAdvanceIn(null)}
              />
            ) : null
          }
        />
      </div>

      <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-cn-p-line pt-5">
        {previousLesson ? (
          <PortalButton
            variant="sec"
            onClick={() => onSelectItem("LESSON", previousLesson.id)}
          >
            <ChevronLeft className="h-4 w-4" />
            Previous
          </PortalButton>
        ) : (
          <span />
        )}

        <div className="flex flex-wrap items-center gap-3">
          {isCompleted ? (
            <PortalPill tone="ok">
              <Check aria-hidden="true" className="h-3.5 w-3.5" />
              Completed
            </PortalPill>
          ) : autoCompletes ? (
            // A video lesson completes itself as it is watched, so there is
            // no button to press — saying so is what stops the absence of
            // one reading as a missing control.
            <span className="text-[13px] text-cn-p-ink-2">
              {`Completes as you watch — ${WATCHED_PERCENT}% played, or reaching the end, opens the next lesson.`}
            </span>
          ) : (
            <LessonCompleteButton
              lesson={lesson}
              courseId={courseId}
              canInteract={canInteract}
            />
          )}
          {nextLesson && (
            <PortalButton
              variant={isCompleted ? "pri" : "sec"}
              onClick={() => onSelectItem("LESSON", nextLesson.id)}
              disabled={isNextLocked}
              title={
                isNextLocked
                  ? nextLesson.lock_info?.reason ||
                    "Watch this lesson's video through to open the next one."
                  : undefined
              }
            >
              {isNextLocked && <Lock aria-hidden="true" className="h-4 w-4" />}
              Next lesson
              {!isNextLocked && <ChevronRight className="h-4 w-4" />}
            </PortalButton>
          )}
        </div>
      </div>
    </article>
  );
}
