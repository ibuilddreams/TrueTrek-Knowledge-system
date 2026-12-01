# Store product photographs

The product shots `seeddata` attaches to the seven starter listings in
`_product_defs.py`.

**Provenance:** these are the client's own Cool Nerdz product images, supplied
by them for this catalog. They are not stock photography and carry no
third-party licence — unlike `../course_images/`, whose CC0 sources are
credited in its own `CREDITS.md`.

**Why they live in the repository** rather than being downloaded at seed time,
the same reason the course thumbnails do: a seed run on a server with no
outbound network still ends with a shop that has pictures, and a merch listing
without one is a blank card. `--skip-assets` skips them.

| File | Listing |
| --- | --- |
| `legacy-tee-black.jpg`, `legacy-tee-grey.jpg` | Build Your Legacy Tee |
| `legacy-backpack-front.jpg`, `legacy-backpack-graffiti.jpg` | Build Your Legacy Backpack |
| `laptop-sleeve.jpg` | Learn · Play · Achieve Laptop Sleeve |
| `legacy-tumbler.jpg` | Build Your Legacy Tumbler |
| `insulated-bottle.jpg` | Learn · Play · Achieve Insulated Bottle |
| `logo-mug-front.jpg`, `logo-mug-wordmark.jpg`, `logo-mug-diagonal.jpg` | Coolnerdz Logo Mug |
| `learn-study-achieve-mug.jpg` | Learn · Study · Achieve Mug |

Adding a photograph means dropping the file here and naming it in that
listing's `images` list. It is attached only to a product whose gallery is
still empty, so an admin's own uploads are never replaced on a reseed.
