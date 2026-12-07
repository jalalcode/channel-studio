# Covers by niche

`scripts/make_cover.py` draws a 1600×2560 JPG (the 1:1.6 ratio KDP, Google Play, Apple and Kobo
accept), always setting the type itself so Arabic and every script render correctly.

## Choosing the niche key

| Niche key | For | Layout | Look |
|---|---|---|---|
| `islamic` | Quran, hadith, fiqh, seerah, aqeedah, Islamic manners | geometric | 8-point star lattice, mihrab arch panel, gold on emerald / navy / teal / burgundy |
| `history`, `heritage` | history, civilizations, heritage | classic | double gold frame, rosette, star texture, deep reds/blues or parchment |
| `poetry`, `literature` | poetry, essays, classic literature | classic | Ruqaa calligraphic title (Arabic), parchment or deep tones |
| `biography`, `law` | biographies, memoirs, law, politics | classic | sober frame, slate/navy |
| `novel-thriller`, `novel-mystery` | thriller, crime, detective | cinematic | night city skyline, lit windows, red or blue glow |
| `novel-fantasy` | fantasy, legends | cinematic | moon over layered mountains, stars, gold glow |
| `novel-scifi` | science fiction, space | cinematic | ringed planet, starfield, teal |
| `novel-romance` | romance | cinematic | sunset over the sea, pink/purple |
| `novel-horror` | horror | cinematic | dark forest, red glow, heavy grain |
| `novel-historical` | historical novel, desert epics | cinematic | sun over dunes, warm sand tones |
| `novel-drama` | general/social fiction | cinematic | dusk mountains, muted tones |
| `children-story` | picture books, kids' stories | kids | sky, sun or moon and stars, clouds, hills, flowers, stroked title, age badge |
| `children-education` | kids' learning books | kids | brighter meadow palette |
| `self-help` | habits, success, motivation | bold | huge start-aligned title, last line in accent, big circle |
| `business`, `finance`, `marketing` | business, money, sales | bold | high-contrast blocks |
| `psychology`, `philosophy` | ideas, mind | minimal | Swiss style: cream, big circle, thin rules |
| `guide`, `general` | how-to, manuals, anything else | minimal | clean block or circle, volume number |
| `science`, `math` | science, mathematics | geometric | hex molecule grid / square grid, dark tech palette |
| `technology`, `programming` | tech, AI, coding | geometric | circuit traces, Kufi title (Arabic) |
| `health`, `nutrition`, `parenting`, `environment` | wellbeing | nature | soft gradients, leaves, pastel |
| `cooking` | recipes | nature | warm kitchen palette, herbs |
| `academic`, `textbook`, `language` | university and school books | academic | colored top block with grid, accent band, paper bottom |
| `travel` | travel, geography | cinematic | sunrise over mountains |

Words also work (`--niche "رواية بوليسية"`, `--niche cuisine`): they are matched to a key; unknown
words fall back to `general`. `python scripts/make_cover.py --list` prints every key and palette.

## Options

| Option | Use |
|---|---|
| `--title`, `--subtitle`, `--author`, `--publisher` | text on the cover |
| `--series "name" --number 2` | series line or badge; volume number |
| `--age 6-8` | age badge (kids) / level line (academic) |
| `--lang ar` | language (guessed from the title if omitted) |
| `--variants 3` | three covers with different palettes + `<name>_preview.jpg` side by side |
| `--palette name`, `--layout name` | force a palette or layout |
| `--vary-by-number` | series: each volume takes the next palette of the niche |
| `--art file.png` | illustration under the typography (full bleed, auto-shaded for legibility) |
| `--seed N` | different random details (stars, buildings, leaves) |

## Rules of a professional cover (check the preview against them)

1. Title readable as a 200-px-tall thumbnail (that is how stores show it): short title, big type.
2. One focal image or shape; no clutter behind the title.
3. Genre signals right: readers of each niche expect the look above.
4. Consistent series: same layout, fonts and placement; only number/palette changes.
5. No spelling mistakes; author name exactly as the user wrote it.
6. Leave the cover free of fake badges, fake reviews or "bestseller" claims.

## AI illustration for `--art` (when the agent can generate images)

Ask for a vertical 2:3 or 5:8 illustration, **no text, no letters, no logos**, with calm space
where the layout puts the title (top third for kids and classic, bottom third for cinematic,
middle for geometric). Recipes:

- children: "Children's book illustration, [hero description from the character sheet] [action],
  soft watercolor/gouache, warm light, simple background, vertical, empty sky in the top third,
  no text"
- fantasy/historical novel: "Cinematic matte painting of [scene], dramatic light, vertical, dark
  lower third, no text"
- thriller: "Moody night street of [city], rain reflections, silhouette, vertical, no text"
- self-help/business: prefer the bold layout without art; if art, "minimal flat illustration of
  [metaphor], large negative space, no text"
- religious: no people or faces when depicting prophets or companions; prefer architecture,
  calligraphy-free ornament, landscapes, lanterns, books.

Then: `python scripts/make_cover.py --title … --niche … --art art.png --out cover.jpg`.
