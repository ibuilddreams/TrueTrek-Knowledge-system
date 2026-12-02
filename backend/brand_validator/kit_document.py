"""Renders a generated `BrandKit` into the PDF the athlete actually sends.

This file is the product. Everything else in the builder produces structured
data; this is the one-page document a sponsor opens — and it is also the exact
bytes `MediaKitReview` is run against, so the athlete is scored on the thing
they will send rather than on a description of it.

Two things it deliberately leaves out, both because **this page is written for
the sponsor, not for the athlete**: `gaps_to_fill`, which is coaching about
what the kit is still missing and would read to a sponsor as a list of
admissions; and `brand_voice`, which is a note to the athlete about how to
post. Both are on the screen in the portal, where their reader is.

Set in Helvetica, as the course handouts and the class notes are. A media kit
competes on looking considered rather than on carrying a typeface nobody can
name, and one product whose PDFs are all set the same way reads as one
product — so the design work here is in the hierarchy, the rule weights and
the two tinted bands, not in a font file.

reportlab is an optional import, exactly as in
`class_sessions/notes_document.py` and `courses/.../_handouts.py`. Without it
the kit still generates and still renders in the portal — what is lost is the
download and the automatic validation, which `kit_services` reports in plain
words rather than failing the generation.
"""

import logging

logger = logging.getLogger("brand_validator")

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        HRFlowable,
        KeepTogether,
        ListFlowable,
        ListItem,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    PDF_AVAILABLE = True
except ImportError:  # pragma: no cover - exercised only where reportlab is absent
    PDF_AVAILABLE = False

INK = "#14181F"
MUTED = "#5B6472"
RULE = "#DFE3EA"
#: The tint behind a table header or a package card. Deliberately a fixed grey
#: rather than a wash of the athlete's accent: the accent is whatever colour
#: the model picked, and a 10% tint of an unknown hue is as likely to be muddy
#: as it is to be handsome.
TINT = "#F4F6F9"
#: Used when the kit's own palette gives nothing dark enough to set type in.
FALLBACK_ACCENT = "#1D4ED8"

PAGE_MARGIN_INCHES = 0.72
#: The usable width inside those margins, which every full-width table shares.
CONTENT_WIDTH_INCHES = 8.5 - (2 * PAGE_MARGIN_INCHES)


def _escape(text):
    """reportlab's Paragraph parses its input as mini-HTML.

    An athlete writing "me & my team" or "under 18 < 25" would otherwise lose
    the rest of the paragraph, so everything from the model or the student is
    escaped before it is handed over.
    """
    return (
        str(text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _expand_hex(value):
    """`#abc` -> `#aabbcc`. The schema asks for six digits; models send three."""
    raw = str(value or "").strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    return raw if len(raw) == 6 else ""


def _relative_luminance(hex_value):
    raw = _expand_hex(hex_value)
    if not raw:
        return 1.0
    try:
        r, g, b = (int(raw[index : index + 2], 16) / 255 for index in (0, 2, 4))
    except ValueError:
        return 1.0
    # Perceived brightness, good enough to answer the only question asked of
    # it: is this colour dark enough to read white type on?
    return 0.299 * r + 0.587 * g + 0.114 * b


def pick_accent(palette):
    """The darkest colour in the kit's own palette that type can be set in.

    The generated palette is the one piece of invention in a kit otherwise
    built entirely from the athlete's answers (a colour is a design choice,
    not a claim), so it is worth actually using — but a pale "Chalk" swatch
    behind white type is an unreadable masthead, hence the luminance gate.
    """
    candidates = [
        (_relative_luminance(entry.get("hex")), f"#{_expand_hex(entry.get('hex'))}")
        for entry in (palette or [])
        if isinstance(entry, dict) and _expand_hex(entry.get("hex"))
    ]
    readable = sorted((item for item in candidates if item[0] <= 0.55), key=lambda item: item[0])
    return readable[0][1] if readable else FALLBACK_ACCENT


def _styles(accent):
    base = getSampleStyleSheet()
    return {
        # --- the masthead, set in white on the accent ---
        "name": ParagraphStyle(
            "KitName",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=25,
            leading=28,
            alignment=TA_LEFT,
            textColor=colors.white,
            spaceAfter=3,
        ),
        "tagline": ParagraphStyle(
            "KitTagline",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=colors.white,
            spaceAfter=4,
        ),
        "meta": ParagraphStyle(
            "KitMeta",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=11,
            # Not pure white: the profile line is the third thing read, and
            # three identical whites in a band is a wall rather than an order.
            textColor=colors.Color(1, 1, 1, alpha=0.78),
        ),
        # --- the page ---
        "heading": ParagraphStyle(
            "KitHeading",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=colors.HexColor(accent),
            spaceBefore=0,
            spaceAfter=3,
        ),
        "lede": ParagraphStyle(
            "KitLede",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            textColor=colors.HexColor(INK),
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "KitBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.6,
            leading=13.4,
            textColor=colors.HexColor(INK),
            spaceAfter=4,
        ),
        "term": ParagraphStyle(
            "KitTerm",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.6,
            leading=12.5,
            textColor=colors.HexColor(INK),
            spaceAfter=1,
        ),
        "bullet": ParagraphStyle(
            "KitBullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.6,
            leading=13.2,
            textColor=colors.HexColor(INK),
        ),
        "detail": ParagraphStyle(
            "KitDetail",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12.4,
            textColor=colors.HexColor(MUTED),
            spaceAfter=5,
        ),
        "packname": ParagraphStyle(
            "KitPackName",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            textColor=colors.HexColor(accent),
            spaceAfter=2,
        ),
        "packbody": ParagraphStyle(
            "KitPackBody",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.6,
            leading=11.6,
            textColor=colors.HexColor(MUTED),
            spaceAfter=3,
        ),
        "packitem": ParagraphStyle(
            "KitPackItem",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.6,
            leading=11.6,
            textColor=colors.HexColor(INK),
            spaceAfter=1.5,
        ),
        "contact": ParagraphStyle(
            "KitContact",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=14,
            textColor=colors.HexColor(INK),
        ),
        "contactmeta": ParagraphStyle(
            "KitContactMeta",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.8,
            leading=12,
            textColor=colors.HexColor(MUTED),
        ),
    }


def _masthead(kit, styles, accent):
    """The name block, reversed out of the athlete's own accent colour.

    A flowed single-cell table rather than something drawn on the canvas, so a
    long name wraps and pushes the page down instead of running off the edge.
    """
    inner = [Paragraph(_escape(kit.athlete_name or "Athlete media kit"), styles["name"])]
    if kit.tagline:
        inner.append(Paragraph(_escape(kit.tagline), styles["tagline"]))
    if kit.sport_line:
        inner.append(Paragraph(_escape(kit.sport_line), styles["meta"]))

    table = Table([[inner]], colWidths=[CONTENT_WIDTH_INCHES * inch], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(accent)),
                ("LEFTPADDING", (0, 0), (-1, -1), 18),
                ("RIGHTPADDING", (0, 0), (-1, -1), 18),
                ("TOPPADDING", (0, 0), (-1, -1), 17),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 17),
            ]
        )
    )
    return [table, Spacer(1, 14)]


def _section(title, flowables, styles, accent):
    """A heading, its hairline, and its contents.

    The heading is kept with **its first flowable only**, not with the whole
    section. A heading stranded at the foot of a page reads as a document that
    ran out, which is what `KeepTogether` is here to prevent — but applying it
    to an entire section pushes a long list wholesale onto the next page and
    leaves a third of a page white, which looks just as unfinished. Keeping
    the pair and letting the rest flow fixes the first without buying the
    second.
    """
    if not flowables:
        return []

    heading = [
        Paragraph(_escape(title).upper(), styles["heading"]),
        HRFlowable(
            width="100%", thickness=0.9, color=colors.HexColor(accent), spaceAfter=7
        ),
    ]
    first, rest = flowables[0], list(flowables[1:])
    return [KeepTogether([*heading, first]), *rest, Spacer(1, 12)]


def _bullets(items, styles, accent):
    """A list whose bullets sit on the same baseline as the words.

    `bulletFontSize` is the text size rather than something smaller: reportlab
    aligns a bullet by its own font's baseline, so a 6pt dot against 9.6pt
    type floats visibly above the line it belongs to.
    """
    return ListFlowable(
        [
            ListItem(Paragraph(_escape(item), styles["bullet"]), leftIndent=14)
            for item in items
        ],
        bulletType="bullet",
        bulletFontName="Helvetica",
        bulletFontSize=9.6,
        bulletColor=colors.HexColor(accent),
        leftIndent=14,
        spaceAfter=2,
    )


def _title_detail_flowables(entries, styles):
    flowables = []
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        title = entry.get("title")
        detail = entry.get("detail")
        if title:
            flowables.append(Paragraph(_escape(title), styles["term"]))
        if detail:
            flowables.append(Paragraph(_escape(detail), styles["detail"]))
    return flowables


def _audience_table(platforms, styles, accent):
    """The follower table — the first thing a sponsor's eye goes to.

    Columns are dropped when the whole kit has nothing in them: an
    "Engagement" header over four blank cells advertises the one number the
    athlete could not supply.
    """
    rows = [row for row in (platforms or []) if isinstance(row, dict) and row.get("platform")]
    if not rows:
        return []

    show_handle = any(str(row.get("handle") or "").strip() for row in rows)
    show_engagement = any(str(row.get("engagement") or "").strip() for row in rows)

    header = ["Platform"]
    if show_handle:
        header.append("Handle")
    header.append("Followers")
    if show_engagement:
        header.append("Avg. engagement")

    body = [header]
    for row in rows:
        line = [str(row.get("platform") or "")]
        if show_handle:
            line.append(str(row.get("handle") or ""))
        line.append(str(row.get("followers") or "—"))
        if show_engagement:
            line.append(str(row.get("engagement") or "—"))
        body.append(line)

    # The follower column carries the number a sponsor is buying, so it gets
    # the room; the rest share what is left.
    available = CONTENT_WIDTH_INCHES * inch
    weights = [1.1] + ([1.3] if show_handle else []) + [1.0] + ([1.2] if show_engagement else [])
    total = sum(weights)
    widths = [available * weight / total for weight in weights]

    followers_column = 1 + (1 if show_handle else 0)

    table = Table(body, colWidths=widths, hAlign="LEFT", repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(TINT)),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                # The number itself is set bold, because it is the line of the
                # table anybody actually reads.
                ("FONTNAME", (followers_column, 1), (followers_column, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 7.6),
                ("FONTSIZE", (0, 1), (-1, -1), 9.4),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor(MUTED)),
                ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor(INK)),
                ("LINEBELOW", (0, 0), (-1, 0), 0.9, colors.HexColor(accent)),
                ("LINEBELOW", (0, 1), (-1, -2), 0.5, colors.HexColor(RULE)),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return [table, Spacer(1, 4)]


def _package_table(packages, styles, accent):
    """The tiers, side by side as cards.

    A row of columns rather than a stacked list: a sponsor reads packages by
    comparing them, and three headings down a page is a document that has to
    be scrolled back through to be compared.
    """
    cards = []
    for package in packages or []:
        if not isinstance(package, dict) or not package.get("name"):
            continue
        cell = [Paragraph(_escape(package["name"]), styles["packname"])]
        if package.get("description"):
            cell.append(Paragraph(_escape(package["description"]), styles["packbody"]))
        for item in package.get("includes") or []:
            if item:
                cell.append(Paragraph(f"•&nbsp;&nbsp;{_escape(item)}", styles["packitem"]))
        cards.append(cell)

    if not cards:
        return []

    available = CONTENT_WIDTH_INCHES * inch
    gutter = 10
    width = (available - gutter * (len(cards) - 1)) / len(cards)

    table = Table([cards], colWidths=[width] * len(cards), hAlign="LEFT")
    style = [
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(TINT)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 11),
        ("TOPPADDING", (0, 0), (-1, -1), 11),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
        ("LINEABOVE", (0, 0), (-1, 0), 2, colors.HexColor(accent)),
    ]
    # The gutter is drawn as a white rule between cards rather than as cell
    # padding, so the tinted blocks read as separate cards.
    for index in range(len(cards) - 1):
        style.append(("LINEAFTER", (index, 0), (index, 0), gutter, colors.white))
    table.setStyle(TableStyle(style))

    return [table, Spacer(1, 4)]


def _contact_band(kit, styles, accent):
    """The closing block: what to do, and how to reach them."""
    contact = kit.contact if isinstance(kit.contact, dict) else {}

    lines = []
    if kit.call_to_action:
        lines.append(Paragraph(_escape(kit.call_to_action), styles["body"]))

    reach = " · ".join(
        part
        for part in (contact.get("email"), contact.get("phone"), contact.get("website"))
        if str(part or "").strip()
    )
    if reach:
        lines.append(Paragraph(_escape(reach), styles["contact"]))

    socials = [item for item in (contact.get("socials") or []) if item]
    if socials:
        lines.append(Paragraph(_escape(" · ".join(socials)), styles["contactmeta"]))

    if not lines:
        return []

    table = Table([[lines]], colWidths=[CONTENT_WIDTH_INCHES * inch], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(TINT)),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    return [table]


def _page_furniture(kit, accent):
    """The running foot, drawn on every page.

    A media kit is forwarded, printed and put on a pile, so page two has to
    say whose it is — and a sponsor comparing three kits needs the name
    without going back to the top.
    """

    def draw(canvas, document):
        canvas.saveState()
        width, _height = LETTER
        margin = PAGE_MARGIN_INCHES * inch
        baseline = margin * 0.58

        canvas.setStrokeColor(colors.HexColor(RULE))
        canvas.setLineWidth(0.5)
        canvas.line(margin, baseline + 11, width - margin, baseline + 11)

        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawString(margin, baseline, f"{kit.athlete_name or 'Athlete'} — sponsorship media kit")

        canvas.setFillColor(colors.HexColor(accent))
        canvas.drawRightString(width - margin, baseline, str(canvas.getPageNumber()))
        canvas.restoreState()

    return draw


def build_kit_pdf(kit, destination):
    """Writes `kit` to `destination` (a path or a file-like object).

    Empty sections are omitted rather than printed with a heading over
    nothing — a sponsor reading "Academics and community" above white space
    concludes there is none, which is worse than not asking the question.
    """
    if not PDF_AVAILABLE:  # pragma: no cover - guarded by the caller
        raise RuntimeError("reportlab is not installed")

    accent = pick_accent(kit.color_palette)
    styles = _styles(accent)
    margin = PAGE_MARGIN_INCHES * inch

    document = SimpleDocTemplate(
        destination,
        pagesize=LETTER,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        # Room for the running foot.
        bottomMargin=margin + 14,
        title=f"{kit.athlete_name or 'Athlete'} — sponsorship media kit",
        author=kit.athlete_name or "Cool Nerds",
        subject="Sponsorship media kit",
    )

    story = _masthead(kit, styles, accent)

    if kit.bio:
        story.append(Paragraph(_escape(kit.bio), styles["lede"]))
        story.append(Spacer(1, 10))

    story += _section(
        "What I stand for", _title_detail_flowables(kit.brand_pillars, styles), styles, accent
    )

    audience = []
    if kit.audience_summary:
        audience.append(Paragraph(_escape(kit.audience_summary), styles["body"]))
    audience += _audience_table(kit.social_platforms, styles, accent)
    if kit.audience_demographics:
        audience.append(Paragraph(_escape(kit.audience_demographics), styles["detail"]))
    story += _section("My audience", audience, styles, accent)

    story += _section(
        "Why partner with me",
        [Paragraph(_escape(kit.value_proposition), styles["body"])] if kit.value_proposition else [],
        styles,
        accent,
    )
    story += _section(
        "What you get", _title_detail_flowables(kit.deliverables, styles), styles, accent
    )
    story += _section(
        "Partnership options", _package_table(kit.packages, styles, accent), styles, accent
    )
    story += _section(
        "Highlights",
        [_bullets(kit.achievements, styles, accent)] if kit.achievements else [],
        styles,
        accent,
    )
    story += _section(
        "Academics and community",
        [_bullets(kit.academics, styles, accent)] if kit.academics else [],
        styles,
        accent,
    )
    story += _section(
        "Let's work together", _contact_band(kit, styles, accent), styles, accent
    )

    furniture = _page_furniture(kit, accent)
    document.build(story, onFirstPage=furniture, onLaterPages=furniture)
    return destination
