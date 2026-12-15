"use client";

import { useState } from "react";
import { ChevronDown, PlayCircle } from "lucide-react";
import { getVideoEmbedUrl } from "@/lib/videoEmbed";
import CourseSectionHeading from "@/components/features/courses/detail/CourseSectionHeading";

const COLLAPSE_THRESHOLD = 700;

// "Hi, I'm …": the bio, collapsible when long, beside the intro video.
// YouTube and Vimeo links are embedded; any other link falls back to a button.
//
// The section has two shapes because most instructors have no video. **With**
// one it is bio | video, two equal columns. **Without** one, the bio alone at a
// readable measure would leave half the page blank beside it, so the heading
// takes a narrow column of its own and the prose fills the rest — the split the
// cobalt design already uses for a section head (`CobaltSectionHead`'s
// `align="split"`), applied to a section whose body is all prose.
export default function InstructorAbout({ instructor }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const bio = (instructor.bio || "").trim();
  const videoUrl = instructor.intro_video_url;
  const embedUrl = videoUrl ? getVideoEmbedUrl(videoUrl) : null;
  const isLong = bio.length > COLLAPSE_THRESHOLD;
  const isSplit = Boolean(bio) && !videoUrl;

  if (!bio && !videoUrl) return null;

  const heading = (
    <CourseSectionHeading id="instructor-about-heading" tone="cobalt">
      Hi, I&apos;m {instructor.name}
    </CourseSectionHeading>
  );

  const prose = bio && (
    <div className="min-w-0">
      <p
        className={`leading-[1.7] whitespace-pre-line text-cn-ink-2 ${
          isSplit ? "max-w-[72ch]" : "max-w-[68ch]"
        } ${isLong && !isExpanded ? "line-clamp-[12]" : ""}`}
      >
        {bio}
      </p>
      {isLong && (
        <button
          type="button"
          onClick={() => setIsExpanded((value) => !value)}
          aria-expanded={isExpanded}
          className="mt-3 inline-flex items-center gap-1 text-cn-sm font-semibold text-cn-accent transition-colors hover:text-cn-accent-2"
        >
          {isExpanded ? "Show less" : "Show more"}
          <ChevronDown
            className={`h-4 w-4 transition-transform ${isExpanded ? "rotate-180" : ""}`}
          />
        </button>
      )}
    </div>
  );

  if (isSplit) {
    return (
      <section
        aria-labelledby="instructor-about-heading"
        className="grid grid-cols-1 gap-x-10 gap-y-2 md:grid-cols-[minmax(0,4fr)_minmax(0,8fr)]"
      >
        <div className="min-w-0">{heading}</div>
        {prose}
      </section>
    );
  }

  return (
    <section
      aria-labelledby="instructor-about-heading"
      className={`grid grid-cols-1 gap-10 ${bio && videoUrl ? "lg:grid-cols-2" : ""}`}
    >
      {bio && (
        <div className="min-w-0">
          {heading}
          {prose}
        </div>
      )}

      {videoUrl && (
        <div className="min-w-0">
          {embedUrl ? (
            <div className="aspect-video overflow-hidden rounded-cn-lg border border-cn-rule bg-cn-ink shadow-cn-2">
              <iframe
                src={embedUrl}
                title={`${instructor.name} — introduction video`}
                loading="lazy"
                allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowFullScreen
                referrerPolicy="strict-origin-when-cross-origin"
                className="h-full w-full"
              />
            </div>
          ) : (
            <a
              href={videoUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex h-11 items-center gap-2 rounded-cn-sm border border-cn-rule-strong bg-white px-5 text-cn-sm font-semibold text-cn-ink no-underline shadow-cn-1 transition-colors duration-150 ease-cn-out hover:border-cn-ink"
            >
              <PlayCircle className="h-4 w-4" />
              Watch introduction
            </a>
          )}
        </div>
      )}
    </section>
  );
}
