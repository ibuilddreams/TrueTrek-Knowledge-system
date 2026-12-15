# Seeded instructor portraits

One photograph per name in `seeddata.TEACHER_NAMES`, named after that
teacher's slug and mapped to them by `_instructor_images.py`.

Shipped in the repository rather than downloaded — the same rule
`../course_images/` and `../advisor_images/` follow, and for the same reason: a
seed run on a server with no outbound network still ends with a faculty that
has faces. They replaced `https://i.pravatar.cc/400?img=N`, which was fetched
at seed time and handed out by list position, so a demo environment showed the
teachers as a row of unposed snapshots with no relation to the names beside
them.

## These are stock portraits of models, standing in for demo accounts

Every teacher in `TEACHER_NAMES` is **invented**, and so is the biography
`build_instructor_profile` writes for them. Nothing here is a photograph of
anybody who teaches on this platform, and none of these files may ever be put
on a real person's profile — that is `../advisor_images/`' rule read the other
way round: a portrait beside a name is an identity claim, so a real advisor
gets only their own photograph and a fictional instructor gets only a model's.

The **gender a file is mapped to follows the teacher's first name**, because
the previous random assignment put a man's photograph on "Emily Rodriguez" and
a woman's on "Daniel Thompson", which is the first thing anybody notices on a
page of faces. Nothing is matched on a **surname**: a name does not say what
somebody looks like, and the set is simply kept varied in age and ethnicity.

## Licensing

Every file is **CC0 1.0 (public domain dedication)**, sourced from
[StockSnap.io](https://stocksnap.io) through the
[Openverse](https://openverse.org) API with `license=cc0&source=stocksnap` —
the same provenance as `../course_images/`. CC0 waives all rights: no
attribution is required and commercial use is permitted. The credits below are
recorded so each file's provenance can be re-checked, not because they are a
licence condition.

Each was centre-cropped to **512x640** (4:5, JPEG quality 84, progressive),
which is the 2x size of the largest box the product draws a portrait in — the
`w-64` photograph on the instructor page's hero.

| File | Teacher | Title | Photographer | Licence | Source |
| --- | --- | --- | --- | --- | --- |
| `michael-carter.jpg` | Michael Carter | Business Man | Direct Media | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/business-man-IVZBYWKEFM) |
| `sarah-bennett.jpg` | Sarah Bennett | Woman Business | Kristin Hardwick | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/woman-business-X0XJR9QNN8) |
| `david-nguyen.jpg` | David Nguyen | Male Professional | Kristin Hardwick | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/male-professional-LLBULYYEGR) |
| `emily-rodriguez.jpg` | Emily Rodriguez | Business Woman | Direct Media | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/business-woman-FPQIEQBMPA) |
| `james-whitfield.jpg` | James Whitfield | Businessman Thinking | Burst | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/businessman-thinking-TGG4JHNHB8) |
| `olivia-martinez.jpg` | Olivia Martinez | Person Smiling | Matt Moloney | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/person-smiling-QH2V8JROLS) |
| `daniel-thompson.jpg` | Daniel Thompson | Black Portrait | Kristin Hardwick | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/black-portrait-T8VNJRQH7F) |
| `robert-ellison.jpg` | Robert Ellison | Senior Business | Direct Media | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/senior-business-UTEZRDTKPP) |
| `natalie-brooks.jpg` | Natalie Brooks | Smiling Woman | Matt Moloney | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/smiling-woman-WLGDCCGCAL) |

## Adding a teacher

Add the name to `TEACHER_NAMES`, drop a 512x640 CC0 portrait in here under
that teacher's slug, and add the row above. A teacher with no file of their own
falls back to cycling this pool, which is the old behaviour and is only ever a
stop-gap — two teachers wearing one face is exactly what the mapping exists to
prevent.
