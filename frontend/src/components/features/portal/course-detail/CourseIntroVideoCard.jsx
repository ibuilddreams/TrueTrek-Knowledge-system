"use client";

import PortalCard from "../shell/PortalCard";
import { PortalKicker } from "../shell/PortalUI";
import VideoLessonPlayer from "./VideoLessonPlayer";
import { deliveryModeLabel, introVideoCopy } from "@/lib/courseDeliveryMode";

// The one video a course carries above its modules — the course's own
// introduction on a self-paced course, the teacher's lesson-zero on a
// teacher-led one, the "what's inside this course" explainer on a
// read-and-watch one. Any of them may have been linked
// (`Course.intro_video_url`) or uploaded (`Course.intro_video_file`); the
// server keeps only one of the pair, so the heading is what tells a student
// which *kind* of video they are looking at, and it comes from
// `lib/courseDeliveryMode` rather than being written out again here.
//
// It plays through `VideoLessonPlayer`, the same player every video lesson
// uses, so a YouTube/Vimeo link, an uploaded file URL and a pasted embed all
// behave exactly as they do inside a lesson.
//
// There is deliberately no "mark as watched": a course's progress is counted
// from its lessons, and inventing a second kind of completion here would make
// the ring on the right disagree with the lessons underneath it.
export default function CourseIntroVideoCard({ course }) {
  const url = course?.intro_video_url;
  const file = course?.intro_video_file;
  const copy = introVideoCopy(course?.delivery_mode);
  if ((!url && !file) || !copy) return null;

  return (
    <PortalCard className="flex flex-col gap-3.5 p-6">
      <PortalKicker>{deliveryModeLabel(course.delivery_mode)}</PortalKicker>
      <h2 className="text-xl font-bold tracking-[-0.01em] text-cn-p-ink">
        {copy.heading}
      </h2>
      <VideoLessonPlayer
        lesson={{
          title: `${course.title || "Course"} — ${copy.heading}`,
          video_url: url,
          file,
        }}
      />
    </PortalCard>
  );
}
