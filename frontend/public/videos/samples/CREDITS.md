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
`DELIVERY_MODE_EXAMPLES`; there is no other reference to either file.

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
playback can begin before the file has arrived), and the audio track dropped —
there is nothing to hear on either and a homepage should not be able to make a
noise. That takes the pair from ~50MB to ~1.5MB. The poster frame beside each
file is a frame of that same clip at the same width, and is what the tile
paints: with `preload="none"` on the player, a visitor who never presses play
downloads the poster and not the film.
