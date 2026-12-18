# Course photographs — The Financial Literacy, Taxes & Wealth Protection Pathway

The four card photographs this pathway's fifty courses are handed out from,
pooled by the `Legacy & Family Offices` category they all sit in. **Shipped in
the repository rather than downloaded**, so `seed_financial_pathway` ends with
a catalog that has pictures on a server with no outbound network;
`_ensure_thumbnail_assets` copies them into
`MEDIA_ROOT/course_thumbnails/seed/` and never overwrites a file already there.

They are the same four files, under the same names, that the retired
`seeddata` command shipped before commit `816d8d4` removed it — recovered from
history rather than re-sourced, so an environment seeded by that command
already holds these exact bytes and nothing is replaced.

All four are CC0 1.0 (public domain dedication): no attribution is required,
and the sources are recorded here so the provenance of anything the product
ships is checkable.

| File | Title | Licence | Source |
| --- | --- | --- | --- |
| `legacy-family-offices-1.jpg` | Accounting Finance | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/accounting-finance-JONMP7TPGK) |
| `legacy-family-offices-2.jpg` | Calculator Numbers | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/calculator-numbers-Y2GUBQIPXD) |
| `legacy-family-offices-3.jpg` | Calculator Numbers | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/calculator-numbers-VVXW9WBTB8) |
| `legacy-family-offices-4.jpg` | Office Work | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | [StockSnap](https://stocksnap.io/photo/office-work-UP9J4EZYNJ) |

`legacy-family-offices-1.jpg` is **also the pathway's own card photograph**,
cropped to the 3:2 the other pathway cards use and converted to WebP as
`frontend/public/images/design/path-financial-literacy.webp`
(`frontend/src/data/pathwayImages.js`). One photograph serving both is
deliberate: it is the only one of the four that reads as personal finance at
card size — a budget on screen and a hand on a calculator, rather than a desk
— and a card and the courses behind it looking like one thing is the point.
