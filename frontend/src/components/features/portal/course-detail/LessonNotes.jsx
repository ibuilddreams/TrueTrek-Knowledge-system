"use client";

import { FileText } from "lucide-react";
import TextLessonViewer from "./TextLessonViewer";
import { PortalSectionLabel } from "../shell/PortalUI";

// The written half of a media lesson: the notes, transcript or worked example
// authored beside a video rather than instead of one.
//
// It renders through `TextLessonViewer`, the same renderer a TEXT lesson's
// body uses, so Markdown and rich text read identically whether a lesson is
// written or watched — one renderer, one set of type styles, and a lesson
// that gains a video later does not change how its prose looks.
//
// The caller decides whether there is anything to show (`hasLessonNotes`):
// this never renders its own empty state, because "no notes" under a video is
// the ordinary case and a panel saying so on every lesson would be noise.
export default function LessonNotes({ lesson, label = "Lesson notes" }) {
  return (
    <section className="mt-6 border-t border-cn-p-line pt-5">
      <PortalSectionLabel size="lg" className="flex items-center gap-1.5 px-0 pt-0">
        <FileText aria-hidden="true" className="h-3.5 w-3.5" />
        {label}
      </PortalSectionLabel>
      <div className="mt-2">
        <TextLessonViewer lesson={lesson} />
      </div>
    </section>
  );
}
