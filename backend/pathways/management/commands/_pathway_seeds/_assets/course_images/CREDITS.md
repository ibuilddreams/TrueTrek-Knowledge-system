# Course card photographs

The pools `seed_pathways` cards its courses from, **shipped in the repository
rather than downloaded** so a seed run on a server with no outbound network
still ends with a catalog that has pictures.

One pool of four per `courses.Category`, named `<category slug>-1..4.jpg`.
A seed names the category its courses sit in and the pool follows from that,
which is why two pathways in one category share a pool and a pathway in a
category with no pool here is created without thumbnails rather than failing.
The four are handed out by each course's rank in title order within its whole
category — the order every catalog surface lists courses in — so the repeats
fall on a diagonal rather than side by side in a row.

`seed_pathways._ensure_thumbnail_assets` copies them into
`MEDIA_ROOT/course_thumbnails/seed/` and **never overwrites a file already
there**. These are the same files, under the same names, that the retired
`seeddata` command shipped before commit `816d8d4` removed it — recovered from
history rather than re-sourced, so an environment seeded by that command
already holds these exact bytes and nothing is replaced.

All of them are CC0 1.0 (public domain dedication): no attribution is
required, and the sources are recorded here so the provenance of anything the
product ships is checkable.

## Legacy & Family Offices

Carries The Financial Literacy, Taxes & Wealth Protection Pathway.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `legacy-family-offices-1.jpg` | Accounting Finance | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/accounting-finance-JONMP7TPGK) |
| `legacy-family-offices-2.jpg` | Calculator Numbers | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/calculator-numbers-Y2GUBQIPXD) |
| `legacy-family-offices-3.jpg` | Calculator Numbers | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/calculator-numbers-VVXW9WBTB8) |
| `legacy-family-offices-4.jpg` | Office Work | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/office-work-UP9J4EZYNJ) |

## Professional

Carries The Post-Sport Career & Identity Transition Pathway, and is the pool
the catalog's existing CEO / Branding / Entrepreneur courses already use — so
these four are shipped under the names those courses already point at, and
copying them in can only ever restore a picture, never change one.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `professional-1.jpg` | Team Meeting | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/team-meeting-JBW2PXDOL6) |
| `professional-2.jpg` | Business Team | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/business-team-Q1OSKR7D42) |
| `professional-3.jpg` | Writing Papers | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/writing-papers-Y01VDYAX63) |
| `professional-4.jpg` | Work Business | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/work-business-J5LXKNDREC) |

## Athletic

Carries The Athletic Recruiting, NIL & Agent Literacy Pathway, and is the pool
the catalog's existing Recruiting Readiness and Mental Toughness courses
already use — so these four are shipped under the names those courses already
point at, and copying them in can only ever restore a picture, never change
one.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `athletic-1.jpg` | Fitness Runner | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/fitness-runner-OJRAM6WIRV) |
| `athletic-2.jpg` | Shoe Runner | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/shoe-runner-X0BGOIK7NW) |
| `athletic-3.jpg` | Male Fitness | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/male-fitness-ITU4JG3WXJ) |
| `athletic-4.jpg` | Athlete Resting | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/athlete-resting-AFJ2XWSUM0) |

## AI & Digital Skills

Carries The AI Fluency & Future-Proof Digital Skills Pathway, and is the one
pool here that is **not** a set of files the retired `seeddata` shipped: that
command had no AI category, because the catalog had no AI curriculum. These
four are the same four CC0 photographs as its `scholars-founders-*` pool,
copied under this category's own names.

Reusing them is a deliberate compromise and worth knowing about. Of the nine
pools `seeddata` shipped, this is the only one whose subject matter is screens
and code at all — the others are books, classrooms, families, sport, a
carpenter's workshop and an accountant's desk — and a card showing a workshop
over "AI Voice Agents, IVR Routing & 24/7 Customer Intake" is worse than one
repeated between two categories. The consequence is that a course in this
pathway and a Cool Nerds academy course can show the same photograph; replace
these four files with the client's own artwork, under these names, and the
next run picks them up with no code change.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `ai-digital-skills-1.jpg` | Laptop Apple | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/laptop-apple-BUFBDV2NQW) |
| `ai-digital-skills-2.jpg` | Writing Drawing | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/writing-drawing-Y2P39NGLLO) |
| `ai-digital-skills-3.jpg` | Coding Programming | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/coding-programming-SCC00WCQ3I) |
| `ai-digital-skills-4.jpg` | Woman Working | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/woman-working-HIOJW30YKD) |

## Academic

Carries The High School & Secondary School Preparatory Pathway and The College
Preparatory Pathway. These four are the files the retired `seeddata` command
shipped for the Academic category, recovered from history rather than
re-sourced.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `academic-1.jpg` | Books Reading | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/books-reading-CN63QSUO8C) |
| `academic-2.jpg` | Library Books | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/library-books-4TDHSPIMJ6) |
| `academic-3.jpg` | Books Library | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/books-library-GTWPBBTRRN) |
| `academic-4.jpg` | Education Graduation | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/education-graduation-XAL3MIM3OC) |

## Coaches & Mentors

Carries The Coaches' Talent Development & Long-Term Athlete Growth Pathway, and
is the pool the catalog's existing Coaching courses already use. These four are
the files the retired `seeddata` command shipped, recovered from history.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `coaches-mentors-1.jpg` | Basketball Game | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/basketball-game-P8OPJNWLK8) |
| `coaches-mentors-2.jpg` | Hobbies Sports | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/hobbies-sports-HBNGBU52V1) |
| `coaches-mentors-3.jpg` | Football Soccer | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/football-soccer-MJ7XGR7K4C) |
| `coaches-mentors-4.jpg` | Colorrun Rainbowrun | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/colorrun-rainbowrun-02A196D1B8) |

## Gaming

Carries The Gaming, Game Design & Interactive Media Pathway. The catalog had no
gaming photograph pool. These four are the same four CC0 photographs as the
retired `scholars-founders-*` pool (also reused for AI & Digital Skills),
copied under this category's own names — the same compromise AI Fluency already
made, because that is the only shipped pool whose subject is screens and code.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `gaming-1.jpg` | Laptop Apple | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/laptop-apple-BUFBDV2NQW) |
| `gaming-2.jpg` | Writing Drawing | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/writing-drawing-Y2P39NGLLO) |
| `gaming-3.jpg` | Coding Programming | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/coding-programming-SCC00WCQ3I) |
| `gaming-4.jpg` | Woman Working | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/woman-working-HIOJW30YKD) |

## Vocational

Carries The Trades, Certifications & Non-College Careers Pathway and The Solo
Living, Independence & Life-Admin Mastery Pathway. These four are the files the
retired `seeddata` command shipped for the Vocational category, recovered from
history rather than re-sourced — the same way the pools above were.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `vocational-1.jpg` | Carpenter Workshop | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/carpenter-workshop-YPM6VH3FCW) |
| `vocational-2.jpg` | Carpenter Working | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/carpenter-working-ZMQNOXQMZO) |
| `vocational-3.jpg` | Craftsman Drill | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/craftsman-drill-L8IBQZYEAL) |
| `vocational-4.jpg` | Calipers Carpenter | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/calipers-carpenter-GWIDWSKJJJ) |

## Foundation

Carries The Single Parent Empowerment & Family Leadership Pathway, The Health &
Wellness Pathway, The New Parent Mastery Pathway, The Life After 50 Mastery
Pathway, The Good Spouse & Marriage Mastery Pathway and The Self-Improvement
Pathway. Recovered from history, as above.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `foundation-1.jpg` | Student School | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/student-school-KBTSP7FFIY) |
| `foundation-2.jpg` | Child Home | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/child-home-NIUIDH2GSG) |
| `foundation-3.jpg` | People Girls | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/people-girls-Y2AHVPYB51) |
| `foundation-4.jpg` | Mother Child | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/mother-child-1QSVAPCGK5) |

## Legacy

**No seed names this category**, and the pool is shipped for two other reasons.
Three of its photographs are a pathway's card below — it holds the only
pictures in this set of a grandparent, of a newborn and of a couple with their
children, which the Foundation pool does not — and `Legacy` is a real
`courses.Category` in this catalog, so a pathway filed there later cards its
courses with no further work. Recovered from history, as above.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `legacy-1.jpg` | Mother Child | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/mother-child-BNAI6KA86B) |
| `legacy-2.jpg` | Family Playing | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/family-playing-CKT87YHJH0) |
| `legacy-3.jpg` | Father Son | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/father-son-OJYJ8OE9OA) |
| `legacy-4.jpg` | Grandmother Child | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/grandmother-child-ZK25PFAY2G) |

## Pathway card photographs

Some of the files above are **also** a pathway's own card photograph, cropped to
the 3:2 the other cards use and converted to WebP under
`frontend/public/images/design/` (keyed by slug in
`frontend/src/data/pathwayImages.js`). One photograph serving both the card and
the courses behind it is deliberate — a bundle and its contents looking like
one thing is the point.

| Source | Card |
| --- | --- |
| `legacy-family-offices-1.jpg` | `path-financial-literacy.webp` |
| `professional-1.jpg` | `path-post-sport-career.webp` |
| `ai-digital-skills-3.jpg` | `path-ai-fluency.webp` |
| `athletic-1.jpg` | `path-recruiting-nil.webp` |
| `gaming-3.jpg` | `path-gaming.webp` |
| `academic-1.jpg` | `path-high-school-prep.webp` |
| `academic-4.jpg` | `path-college-prep.webp` |
| `coaches-mentors-1.jpg` | `path-developing-talent.webp` |
| `vocational-3.jpg` | `path-trades-certifications.webp` |
| `coaches-mentors-4.jpg` | `path-nonprofit-impact.webp` |
| `legacy-family-offices-4.jpg` | `path-real-estate.webp` |
| `professional-4.jpg` | `path-negotiation-contracts.webp` |
| `professional-2.jpg` | `path-executive-operations.webp` |
| `professional-3.jpg` | `path-public-speaking.webp` |
| `ai-digital-skills-4.jpg` | `path-international-opportunities.webp` |
| `legacy-family-offices-3.jpg` | `path-solo-living.webp` |
| `legacy-4.jpg` | `path-grandparents-legacy.webp` |
| `coaches-mentors-2.jpg` | `path-assistant-coaching.webp` |
| `foundation-4.jpg` | `path-single-parent.webp` |
| `athletic-2.jpg` | `path-health-wellness.webp` |
| `ai-digital-skills-1.jpg` | `path-influencer-creator.webp` |
| `legacy-1.jpg` | `path-new-parent.webp` |
| `athletic-3.jpg` | `path-life-after-fifty.webp` |
| `legacy-2.jpg` | `path-marriage-mastery.webp` |
| `foundation-1.jpg` | `path-self-improvement.webp` |

The seventeen below the line are the pathways the client named on its
suggested-pathway list and has not yet sent curriculum for. Two things about
them differ from the eight above and are worth knowing.

They are **750x500** rather than 800x533. Both are the 3:2 these cards are cut
to; the eight above were cropped from the full-resolution originals, while
these are cropped from the 800x500 JPGs in this folder, and upscaling to match
the larger number would be inventing pixels for nothing — every surface
renders these with `object-cover` into a fixed box.

And a card is **not always from its pathway's own category pool**. Where it is,
that is the rule the eight above follow: a bundle and the courses inside it
look like one thing. Where it is not, subject matter won — the Legacy & Family
Offices pool is accountants' desks and a nonprofit is not, the Vocational pool
is carpentry and living alone is not, and the only photographs here of a
grandparent, a newborn and an older adult training are in pools those pathways
do not sit in. Nothing is lost by it today, because none of these bundles has
any courses to match yet; when their sheets arrive, their courses card from
their own category's pool as usual.

One to replace first when the client sends artwork:
`path-grandparents-legacy.webp` is unmistakably a grandmother and
grandchild, which is why it was chosen, but the kitchen behind them is
decorated for Christmas — a seasonal card on a catalog that is read all year.
It is the only photograph in this set with a grandparent in it, so the
alternative was no picture at all.
