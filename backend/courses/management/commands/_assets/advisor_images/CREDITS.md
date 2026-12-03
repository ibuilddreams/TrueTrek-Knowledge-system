# Advisor portraits

The photographs behind the Cool Nerdz advisory council, shipped in the
repository rather than downloaded — the same rule `../course_images/` follows,
and for the same reason: a seed run on a server with no outbound network still
ends with a roster that has faces.

One file per advisor, named after that advisor's slug in
`_advisor_defs.ADVISOR_DEFS` and in `frontend/src/data/advisoryCouncil.js`
(which holds byte-identical copies under `frontend/public/images/advisors/`,
because the public homepage is static and never reads MEDIA_ROOT).

**These are photographs of real people.** Nothing here may be swapped for a
stock portrait, a lookalike or a generated face, and no file may be added for
an advisor whose photograph has not been confirmed as theirs — a roster card
is an identity claim about somebody who did not write it.

| File | Advisor | Where it came from | Confirmed |
| --- | --- | --- | --- |
| `oumar-hill.jpg` | Oumar Hill | Already in the repository as `frontend/public/images/design/adv-oumar.webp`, from the previous advisory council; converted to JPEG under his slug so one naming rule covers every portrait | Yes — he is the co-founder |
| `antoine-wade.jpg` | Antoine Wade | Labelled portrait supplied in the 26 Nov 2026 product review | Yes |
| `shavaun-ross.jpg` | Shavaun Ross | Zillow agent profile screenshot supplied in the same review | Yes |
| `mj-reynolds.jpg` | MJ Reynolds | Instagram (@mjseesit) screenshot supplied in the same review | Yes — a replacement photo was discussed, so expect this one to be swapped |
| `rodney-pryor.jpg` | Rodney Pryor | USA Basketball profile screenshot supplied in the same review | Yes |
| `ty-edmonds.jpg` | Ty Edmonds | Labelled portrait supplied in the same review | The portrait is his; **which advisor holds the accounting seat is still open** (the transcript said "Evans") |
| `dwayne-moore.jpg` | Dwayne Moore | Facebook (@dwayne.moore.7330) screenshot supplied in the same review | Yes — his advisor *category* is still to be confirmed |
| `mathew-lee-quay-reyes.jpg` | H. Mathew Lee Quay-Reyes | Portrait supplied by the client on 3 Dec 2026, with his own spelling of his name and his working address | Yes |

Deliberately **not** stored here, because the product review left them open:

- **Kelly Leonard** — the Threads photograph supplied has not been confirmed as
  hers. Her card renders her initial until an approved photo arrives.
- **Jeremee Williams**, **Monique Hopkins**, **Linda Hill** — no photograph
  was supplied.
- The two unlabelled **coaching / recruiting** references — the advisor they
  belong to has no confirmed name yet, so there is no card to put them on.

Each of those seeds without an avatar and renders its advisor's initial, which
is what `AdvisorAvatar` and `AdvisorPicker` are both built to do.
