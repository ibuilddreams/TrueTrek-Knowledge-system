"use client";

import { ClipboardCheck } from "lucide-react";
import { parseAssignmentBrief } from "@/lib/assignmentBrief";

// An assignment's instructions, laid out so the three things a student has to
// notice are the three things that stand out: the line that introduces the
// list, the list itself, and the sentence saying what the mark is for.
//
// It replaced a single `whitespace-pre-line` paragraph, where "Submit:", the
// twelve numbered parts and "Graded on whether part 1 is a real conversation
// that happened" were all one run of grey text — so the instruction at the
// top and the grading rule at the bottom, which are the two sentences that
// decide the mark, read as more of the same.
//
// The parsing is in `lib/assignmentBrief.js` and deliberately rewrites
// nothing: the numbers are the author's, because the grading sentence refers
// to them by number.
export default function AssignmentBrief({ description, emptyText }) {
  const blocks = parseAssignmentBrief(description);

  if (blocks.length === 0) {
    return <p className="text-base leading-[1.7] text-cn-p-ink-2">{emptyText}</p>;
  }

  return (
    <div className="flex flex-col gap-3">
      {blocks.map((block, index) => {
        if (block.type === "lead") {
          return (
            <p
              key={index}
              className="text-[17px] leading-[1.5] font-extrabold text-cn-p-ink"
            >
              {block.text}
            </p>
          );
        }

        if (block.type === "steps") {
          return (
            // The author's own numbers, printed rather than generated: a
            // browser-numbered list would renumber them, and the grading
            // sentence underneath refers to "part 1" and "part 7".
            <ul key={index} className="m-0 flex list-none flex-col gap-2 p-0">
              {block.items.map((item) => (
                <li key={item.number} className="flex items-start gap-2.5">
                  <span className="mt-0.5 grid h-6 w-6 flex-none place-items-center rounded-lg bg-cn-p-soft text-[12px] font-bold text-cn-p-soft-ink tabular-nums">
                    {item.number}
                  </span>
                  <span className="text-base leading-[1.7] text-[#1F2937]">{item.text}</span>
                </li>
              ))}
            </ul>
          );
        }

        if (block.type === "grading") {
          return (
            // The one line in the brief that says what the mark is actually
            // for, which is why it is the one block that leaves the reader's
            // prose colour — the same treatment a lesson's callout gets.
            <p
              key={index}
              className="flex items-start gap-2.5 rounded-xl bg-cn-p-soft px-4 py-3.5 text-[15px] leading-[1.6] font-semibold text-cn-p-soft-ink"
            >
              <ClipboardCheck aria-hidden="true" className="mt-0.5 h-[18px] w-[18px] flex-none" />
              <span>{block.text}</span>
            </p>
          );
        }

        return (
          <p key={index} className="text-base leading-[1.7] text-[#1F2937]">
            {block.text}
          </p>
        );
      })}
    </div>
  );
}
