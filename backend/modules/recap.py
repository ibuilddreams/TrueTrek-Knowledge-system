"""The module recap: every lesson of a module in one place, and the cheat
sheet drawn out of them.

It answers two things the curriculum could not before. **A revision page** —
a student who has worked through six lessons over a fortnight has no single
screen to read back before the assignment, and scrubbing through the videos
again is not revision. And **a way back in after a failed quiz cycle**: the
retake gate (`progress.services.get_quiz_retake_gate`) now holds a spent cycle
until the student has read this, because sending somebody straight into a
fourth attempt on the material they have just failed three times teaches them
nothing.

Two properties are the feature rather than details of it.

**Nothing here is authored twice.** The recap is *derived* from the lessons the
module already holds — their descriptions and the written content a lesson
carries (`Lesson.content_data`, which since video lessons gained their written
half is most of them). A second set of summary fields for a teacher to fill in
would be a second copy of the course to keep in step, and it would be empty on
every one of the catalog's existing modules.

**Nothing here is written by a model.** The cheat sheet is the lessons' own
headings, bullets and callouts, lifted in the order they were written. A
generated summary would be a paragraph nobody checked standing in front of
material a student is about to be examined on — and it would cost a provider
call every time somebody opened the page. What a student reads here is what
their teacher wrote.
"""

import re

from lessons.models import Lesson

#: The longest a single cheat-sheet line may run before it is cut. A cheat
#: sheet is scanned rather than read, and a "point" that is three sentences
#: long is a paragraph that wandered in.
MAX_POINT_CHARS = 180

#: How many points one lesson may contribute, and how many the whole sheet
#: may carry. A module of six lessons each with twenty bullets is a document,
#: not a cheat sheet; the lessons themselves are directly above it for
#: anybody who wants all of it.
MAX_POINTS_PER_LESSON = 8
MAX_POINTS_PER_MODULE = 40

#: Markdown lines worth lifting: a heading, a bullet (-, * or 1.) or a
#: blockquote callout — which is the one block `TextLessonViewer` renders out
#: of the reader's prose colour, i.e. the line a lesson wants remembered.
_MD_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(?P<text>.+?)\s*#*\s*$")
_MD_BULLET = re.compile(r"^\s{0,6}(?:[-*+]|\d{1,2}[.)])\s+(?P<text>.+?)\s*$")
_MD_QUOTE = re.compile(r"^\s{0,3}>\s*(?P<text>.+?)\s*$")

#: The HTML counterparts, over content the rich text editor produced and
#: `lessons.sanitize` has already cleaned — so the tag set is small, known and
#: closed, which is what makes a regex honest here rather than a parser.
_HTML_BLOCK = re.compile(
    r"<(h1|h2|h3|li|blockquote)\b[^>]*>(?P<text>.*?)</\1>",
    re.IGNORECASE | re.DOTALL,
)
_HTML_TAG = re.compile(r"<[^>]+>")

#: Inline Markdown that should not reach a cheat-sheet line as punctuation.
#: Only the emphasis marks and link syntax are undone — a line is displayed as
#: plain text, so leaving `**` in it prints the asterisks.
_MD_LINK = re.compile(r"\[(?P<text>[^\]]+)\]\([^)]*\)")
_MD_EMPHASIS = re.compile(r"(\*{1,3}|_{1,3}|`+|~~)")

_HTML_ENTITIES = {
    "&amp;": "&",
    "&lt;": "<",
    "&gt;": ">",
    "&quot;": '"',
    "&#39;": "'",
    "&#x27;": "'",
    "&nbsp;": " ",
}


def _is_html(lesson):
    return lesson.content_format == Lesson.ContentFormat.HTML


def _plain(text):
    """One line of display text: tags and markup out, whitespace collapsed."""
    text = _MD_LINK.sub(lambda match: match.group("text"), text)
    text = _HTML_TAG.sub(" ", text)
    for entity, character in _HTML_ENTITIES.items():
        text = text.replace(entity, character)
    text = _MD_EMPHASIS.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def _shorten(text):
    if len(text) <= MAX_POINT_CHARS:
        return text
    # Cut on a word so a point ends mid-sentence rather than mid-word.
    cut = text[:MAX_POINT_CHARS].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return f"{cut or text[:MAX_POINT_CHARS]}…"


def _starts_a_block(line):
    """Does this line begin a new bullet, heading or callout?"""
    return bool(
        _MD_HEADING.match(line) or _MD_BULLET.match(line) or _MD_QUOTE.match(line)
    )


def _points_from_markdown(content):
    """The headings, bullets and callouts of a Markdown lesson, each as one
    line of text.

    **A point is gathered across the lines it was wrapped onto.** The
    catalog's lessons are hard-wrapped at about seventy columns, so a bullet
    routinely runs over two or three lines; read line by line, "Comparing to a
    salary. An hourly rate must cover unpaid time," is what reaches the cheat
    sheet — a sentence cut at the wrap, which reads as a mistake rather than
    as a summary. So a bullet or callout takes the lines that follow it until
    a blank line or the start of the next block, which is what Markdown itself
    does with them. A heading is a single line by definition and takes none.
    """
    points = []
    pending = None
    in_fence = False

    def flush():
        nonlocal pending
        if pending is not None:
            points.append(" ".join(pending))
            pending = None

    for line in content.splitlines():
        stripped = line.strip()

        # A fenced code block's contents are code, and `# comment` inside one
        # is not a heading.
        if stripped.startswith("```") or stripped.startswith("~~~"):
            flush()
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        # A blank line ends whatever was being gathered.
        if not stripped:
            flush()
            continue

        heading = _MD_HEADING.match(line)
        if heading:
            flush()
            points.append(heading.group("text"))
            continue

        match = _MD_BULLET.match(line) or _MD_QUOTE.match(line)
        if match:
            flush()
            pending = [match.group("text")]
            continue

        # A plain line directly under a bullet or callout is the rest of it.
        # A plain line under nothing is body prose, which a cheat sheet is
        # deliberately not made of.
        if pending is not None and not _starts_a_block(line):
            pending.append(stripped)

    flush()
    return points


def _points_from_html(content):
    return [match.group("text") for match in _HTML_BLOCK.finditer(content)]


def lesson_key_points(lesson):
    """The cheat-sheet lines this lesson contributes, in authored order."""
    content = (lesson.content_data or "").strip()
    if not content:
        return []

    raw = _points_from_html(content) if _is_html(lesson) else _points_from_markdown(content)

    points = []
    seen = set()
    for item in raw:
        text = _shorten(_plain(item))
        # Single words and stray punctuation are table cells and list markers
        # rather than points worth revising.
        if len(text) < 3:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        points.append(text)
        if len(points) >= MAX_POINTS_PER_LESSON:
            break
    return points


def build_module_recap(module, lessons=None):
    """Everything the recap screen renders for one module.

    `lessons` is accepted so a caller that already holds them (the course
    payload does) does not go back to the database for them; it must be in the
    order the student meets them, which is this module's `order, id`.
    """
    if lessons is None:
        lessons = list(Lesson.objects.filter(module=module).order_by("order", "id"))

    summaries = []
    cheat_sheet = []
    points_used = 0

    for lesson in lessons:
        content = (lesson.content_data or "").strip()
        summaries.append(
            {
                "id": lesson.id,
                "title": lesson.title,
                "description": lesson.description or "",
                "content_type": lesson.content_type,
                "content_data": content,
                "content_format": lesson.content_format,
                "duration_minutes": lesson.duration_minutes,
            }
        )

        if points_used >= MAX_POINTS_PER_MODULE:
            continue
        points = lesson_key_points(lesson)[: MAX_POINTS_PER_MODULE - points_used]
        if points:
            points_used += len(points)
            cheat_sheet.append(
                {"lesson_id": lesson.id, "lesson_title": lesson.title, "points": points}
            )

    # Whether there is anything here beyond a list of lesson titles. The
    # screen says so plainly rather than rendering an empty page: a module
    # whose lessons are all video with no notes written yet has no revision
    # material, and pretending otherwise wastes the trip.
    has_written_content = any(summary["content_data"] for summary in summaries)

    return {
        "module": {
            "id": module.id,
            "title": module.title,
            "description": module.description or "",
            "course": module.course_id,
        },
        "lessons": summaries,
        "cheat_sheet": cheat_sheet,
        "has_written_content": has_written_content,
    }
