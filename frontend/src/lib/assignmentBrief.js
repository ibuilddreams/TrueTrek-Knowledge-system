// An assignment's instructions, read into the parts a student actually needs
// to see apart from each other.
//
// `Assignment.description` is one plain-text column, and the catalog's briefs
// are written to a shape: a lead-in line ("Submit:"), a numbered list of the
// things to hand in, and a closing sentence saying what the mark is actually
// for ("Graded on whether part 1 is a real conversation that happened…").
// Rendered as one `whitespace-pre-line` block, all three read as the same
// grey paragraph — so the student misses both the instruction at the top and
// the grading rule at the bottom, which are the two sentences that matter
// most.
//
// **Nothing here rewrites the text.** No renumbering, no reordering, no
// sentence added or dropped: the numbers are referenced by the grading line
// ("part 1", "part 7"), so they are printed exactly as the author wrote them.
// This only decides which run of lines is which kind of block.
//
// **Anything it does not recognise stays a paragraph**, so a brief written in
// another shape — the catalog has plenty, "Part 1. … Part 2. …" — renders as
// prose rather than being forced into a list.

/** A line like "1. Something" or "12) Something". */
const NUMBERED_ITEM = /^\s*(\d{1,2})[.)]\s+(.+)$/;

/** The closing sentence: what the mark is for. */
const GRADING_LINE = /^\s*graded\s+on\b/i;

/** The longest a line may be and still read as a lead-in rather than prose. */
const MAX_LEAD_CHARS = 60;

function isLead(line) {
  const text = line.trim();
  return (
    text.endsWith(":") &&
    text.length <= MAX_LEAD_CHARS &&
    !NUMBERED_ITEM.test(text) &&
    !GRADING_LINE.test(text)
  );
}

/** One paragraph's lines → the blocks it contains. */
function blocksForParagraph(lines) {
  const blocks = [];
  let steps = null;
  let prose = null;

  const flush = () => {
    if (steps) {
      blocks.push({ type: "steps", items: steps });
      steps = null;
    }
    if (prose) {
      blocks.push({ type: "text", text: prose.join(" ") });
      prose = null;
    }
  };

  for (const line of lines) {
    const item = NUMBERED_ITEM.exec(line);
    if (item) {
      if (prose) flush();
      steps = steps || [];
      steps.push({ number: item[1], text: item[2].trim() });
      continue;
    }

    // A line under a numbered item, wrapped rather than new: it belongs to
    // the item above it.
    if (steps && line.trim() && !isLead(line)) {
      steps[steps.length - 1].text += ` ${line.trim()}`;
      continue;
    }

    if (isLead(line)) {
      flush();
      blocks.push({ type: "lead", text: line.trim() });
      continue;
    }

    if (steps) flush();
    prose = prose || [];
    prose.push(line.trim());
  }

  flush();
  return blocks;
}

/**
 * `description` → an array of blocks:
 *
 *   { type: "lead",    text }   the line that introduces the list ("Submit:")
 *   { type: "steps",   items }  [{ number, text }], numbered as written
 *   { type: "grading", text }   what the mark is for
 *   { type: "text",    text }   anything else, one paragraph at a time
 *
 * An empty or blank description gives an empty array, which the caller reads
 * as "no instructions yet" rather than rendering an empty page.
 */
export function parseAssignmentBrief(description) {
  if (typeof description !== "string" || !description.trim()) return [];

  const blocks = [];
  let paragraph = [];

  const flushParagraph = () => {
    if (!paragraph.length) return;
    const joined = paragraph.join(" ").trim();
    if (GRADING_LINE.test(paragraph[0])) {
      // The grading sentence is its own block however it was wrapped.
      blocks.push({ type: "grading", text: joined });
    } else {
      blocks.push(...blocksForParagraph(paragraph));
    }
    paragraph = [];
  };

  for (const line of description.replace(/\r\n/g, "\n").split("\n")) {
    if (!line.trim()) {
      flushParagraph();
      continue;
    }
    paragraph.push(line);
  }
  flushParagraph();

  return blocks;
}
