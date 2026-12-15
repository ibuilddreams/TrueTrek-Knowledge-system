# Sample course videos

Placeholder footage for the homepage's "Three ways to learn" tile
(`components/features/home/PortalBento.jsx`), standing in for a course's own
intro video until Cool Nerds has filmed its own — the way
`/images/design/path-*.webp` stands in for a course thumbnail on the same
tile.

They are kept in this folder rather than beside the briefing room's films in
`/public/videos/` precisely because they are **not ours**: everything in the
folder above is the product's own footage, and nothing here is. Replacing
one is dropping a file in and changing its path in
`DELIVERY_MODE_EXAMPLES`; there is no other reference to either file. Each
file carries a licensed music bed as well as the footage, so a replacement
arrives silent unless its own audio is muxed on — see "The soundtrack" below.

## Where they come from and what they are licensed under

Both are from [Mixkit](https://mixkit.co) under the
[Mixkit Free License](https://mixkit.co/license/), which permits use in a
commercial project with no attribution required and no fee. The credits below
are recorded so the provenance of each file can be re-checked, not because
they are a licence condition. Mixkit's licence does not allow either file to
be redistributed on its own, as stock footage — which is not what this is.

| File | Title | Source |
| --- | --- | --- |
| `self-paced-sample.mp4` | Girl studies late in library to prepare for exam | [mixkit.co](https://mixkit.co/free-stock-video/girl-studies-late-in-library-to-prepare-for-exam-9011/) |
| `read-and-watch-sample.mp4` | Boy reading a book in a library | [mixkit.co](https://mixkit.co/free-stock-video/boy-reading-a-book-in-a-library-4510/) |

Each was downscaled to 960x540 and re-encoded (H.264, CRF 26, `+faststart` so
playback can begin before the file has arrived), which takes the pair from
~50MB to ~1.5MB. The poster frame beside each file is a frame of that same
clip at the same width, and is what the tile paints: with `preload="none"` on
the player, a visitor who never presses play downloads the poster and not the
film.

## The soundtrack, and why it is a separate credit

**Neither clip has audio of its own.** Mixkit's free stock *video* carries no
audio track at all — not a quiet one, none — so there was never anything on
either file to keep, and the first cut of this folder shipped them silent on
the reasoning that a homepage should not be able to make a noise. That
reasoning was answering the wrong question. The player is `controls` with no
`autoplay` and no `muted`, so the only thing that can ever make it speak is a
visitor pressing play; what silence actually bought was a course intro video
that plays with a dead speaker icon, which reads as a broken file rather than
as a placeholder — and the one thing this tile exists to demonstrate is what a
course *opens with*.

So each clip now carries a music bed. The music is a **third-party asset under
a different licence from the footage**, which is why it is credited
separately rather than folded into the table above.

| File | Track | Artist | Source |
| --- | --- | --- | --- |
| `self-paced-sample.mp4` | Lo-Fi 02 | Lily J | [assets.mixkit.co/music/764](https://assets.mixkit.co/music/764/764.mp3) |
| `read-and-watch-sample.mp4` | Curiosity | Diego Nava | [assets.mixkit.co/music/480](https://assets.mixkit.co/music/480/480.mp3) |

Both are from Mixkit under the
[Mixkit Stock Music Free License](https://mixkit.co/license/#musicFree), which
is **not** the Mixkit Free License the footage is under. It permits use in a
commercial project for free and names *web platforms* and *educational
purposes* among its allowed uses, which is exactly what this is, and it
expressly permits modifying an item — which is what muxing one under a video
is. Its prohibitions are worth knowing before either file is reused anywhere
else: **no CDs or DVDs, no TV or radio broadcast, and no video games**, and
the music may not be remixed, incorporated into a music-only track, claimed as
our own, or registered with any rights management service. None of those is
what a background bed under a homepage example is, but all of them are things
somebody could reasonably try next with a file sitting in `/public`.

Two tracks rather than one, deliberately: the tile swaps the panel in place
when a visitor picks a different type, and the same bed under both would make
the second clip sound like the first one restarting.

## How the audio was muxed on

The **video stream was copied, never re-encoded** (`-c:v copy`), so the
picture in both files is bit-for-bit the encode described above and the only
new bytes are the soundtrack — re-encoding to add audio would have spent a
generation of quality on a change that does not touch a pixel. Each bed is cut
from 20s into its track (the opening bars of both fade up from nothing, which
would have read as the audio being broken all over again), trimmed to the
clip, and given a 0.8s fade in and a 1.2s fade out so neither starts or ends
on a cut.

That 20s offset is measured rather than a habit. *Curiosity* opens sparse —
its first seconds sit about 9dB under the body of the track (-23.5dB mean
against -14.5dB at 20s) — so a bed taken from its start would have been thin
for a third of a sixteen-second clip; *Lo-Fi 02* is at full level from the
first bar and takes the same offset only so the two were cut the same way.
Moving either one means re-measuring, with
`ffmpeg -ss <n> -t 3 -i <track> -af volumedetect -f null -`.

Levels were set with `loudnorm` to **about -20 LUFS integrated**, which is a
deliberate choice rather than a default: a stock music track is mastered to
sit around -14 LUFS or louder, and at that level an example panel on a
marketing page is startling. Both land at -20.0 and -20.4 LUFS with true peaks
at -8.4 and -6.9 dBFS, so there is no clipping and a visitor who presses play
with their volume where they left it is not jolted. Audio is AAC-LC, 96kbps,
44.1kHz stereo, which adds ~190KB to each file; that cost is only ever paid by
somebody who presses play, because `preload="none"` still governs the whole
file.

Re-running any of this means re-deriving the levels — check the result with
`ffmpeg -i <file> -af ebur128=peak=true -f null -` rather than trusting that
the filter hit its target, since `loudnorm` in one pass is an approximation.
