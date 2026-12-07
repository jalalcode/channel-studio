# Book source format

Two forms, both built with `python scripts/build_epub.py <source>`.

## A. Project folder with book.json (staged writing, long books)

```
my-book/
  plan.md              ← book card, outline, style sheet, progress (templates/plan.template.md)
  book.json            ← metadata + chapter order (templates/book.example.json)
  chapters/01-intro.md, 02-….md …
  images/…             ← illustrations, charts
  cover.jpg            ← chosen cover (drawn automatically if missing)
  listing.md           ← store text (final stage)
```

### book.json fields

| Field | Meaning |
|---|---|
| `title`, `subtitle`, `author` | shown on title page, cover, metadata |
| `language` | BCP-47 code (`ar`, `en`, `fr`, `ar-MA`…); sets direction (RTL for ar, he, fa, ur…) |
| `direction` | force `rtl` or `ltr` (rarely needed) |
| `description` | store description (plain text) |
| `subjects` | list of keywords/categories |
| `series` | `{"name": "…", "number": 2}` → EPUB 3 collection + Calibre series metadata |
| `niche`, `age` | used when the builder draws the cover |
| `theme` | `default`, `kids`, `classic`, `modern`, `academic` (CSS look) |
| `publisher`, `isbn`, `date`, `rights`, `edition`, `copyright_note` | copyright page and metadata |
| `dedication` | short dedication page |
| `cover` | cover image path, or `false` for none (default: `cover.jpg` if present, else drawn) |
| `cover_art` | text-free illustration to put under the drawn cover's typography |
| `sections` | ordered list of `{"file": "chapters/01.md", "type": "introduction", "title": "…", "notoc": false}` (strings allowed: `"chapters/01.md"`) |
| `toc_depth` | 1 = chapters only, 2 = chapters + `##` sections (default 2) |
| `toc_page` | `false` hides the visible contents page (navigation still exists) |
| `embed_fonts` | e.g. `["Amiri-Regular.ttf", "Amiri-Bold.ttf"]` from `assets/fonts` or the project; first one becomes the body font |
| `extra_css` | CSS appended to the stylesheet |
| `labels` | override UI words, e.g. `{"toc": "الفهرس"}` |
| `output` | output file name without `.epub` (ASCII) |
| `cover_variant`, `cover_palette`, `cover_layout` | the cover the user chose (variant 1–3 of `make_cover.py --variants 3`); the drawn ebook cover and the paperback cover use it |
| `trim`, `paper`, `bleed` | paperback size, paper (white, cream, color, standard-color), bleed (`references/print-kdp.md`) |
| `back_cover`, `tagline`, `author_bio` | paperback back cover text (blank line between paragraphs) |
| `isbn_print` | paperback ISBN (the ebook `isbn` is never reused) |
| `print_font_size`, `chapter_start`, `print_toc`, `print_toc_depth`, `running_heads`, `print_css` | paperback layout options |
| `barcode_image`, `barcode_side` | your own ISBN barcode for the paperback cover (else KDP adds one) |

Section `type` values: `chapter` (default), `part`, `introduction`, `preface`, `foreword`,
`prologue`, `epilogue`, `conclusion`, `appendix`, `glossary`, `bibliography`, `acknowledgments`,
`dedication`, `epigraph`, `afterword`, `index`, `colophon`, `abstract`. Chapters after a `part`
are nested under it in the table of contents until the next part or back-matter section.

## B. One Markdown file with front matter (chat agents, short books)

```markdown
---
title: عنوان الكتاب
subtitle: عنوان فرعي
author: اسم المؤلف
language: ar
niche: children-story
age: 6-8
theme: kids
series: اسم السلسلة
series_number: 1
description: وصف قصير للمتجر.
subjects: قصص أطفال, قيم, شجاعة
dedication: إلى …
---

# مقدمة {type=introduction}
…
# الفصل الأول
…
```

Front matter takes the same keys as book.json, flat: `series` + `series_number`, comma lists for
`subjects` and `embed_fonts`. Each `# heading` starts a new section; put `{type=…}` or `{notoc}`
at the end of that heading.

## Markdown supported

| Write | Result |
|---|---|
| `# Title {type=part}` | section start (H1) with its type |
| `## Sub` … `######` | sub-headings (H2 appear in the table of contents) |
| blank line between paragraphs | paragraphs; two spaces or `\` at line end = line break |
| `**bold**`, `*italic*`, `~~strike~~`, `==highlight==`, `` `code` `` | inline styles |
| `[text](https://…)`, bare URLs | links |
| `![alt text](images/x.png "Caption")` alone on a line | figure with caption |
| `- item`, `1. item`, indented sub-items, `- [x] done` | lists, nested, checklists |
| `> quote` | blockquote |
| pipe tables with `|---|`, `:---:` center, `---:` end | tables |
| fenced code with ``` | code block (always LTR) |
| `---` | scene break (* * *) |
| `text[^1]` and `[^1]: note` | footnotes at the end of the section, linked both ways |
| `\pagebreak` | page break (picture books: one page per break) |
| `<svg …>…</svg>`, `<div>`, `<table>`, `<figure>` blocks | passed through as XHTML (must be well-formed) |

### Boxes

```markdown
:::tip عنوان اختياري
محتوى بالـ Markdown، يمكن أن يحتوي قوائم وصورًا.
:::
```

Kinds: `note`, `tip`, `warning`, `important`, `definition`, `example`, `exercise`, `activity`,
`question`, `quiz`, `answer`, `summary`, `keypoints`, `objectives`, `info`, `fact`, `case`, `rule`,
`reflection`, `story`, `quote`, `ayah`, `hadith`. Unknown kinds render as `note`. Boxes can nest.

### Picture-book page pattern

```markdown
# ريم والقمر الصغير

![ريم تقف عند النافذة ليلًا وتنظر إلى قمر صغير حزين](images/p01.png)

في ليلةٍ هادئة، رأت ريمُ قمرًا صغيرًا يبكي.

\pagebreak

![…](images/p02.png)

…
```

## Rules the builder enforces or warns about

- Images must be inside the project (no web URLs); JPG/PNG preferred, SVG fine for EPUB 3 readers,
  WebP warned (Kindle and older readers).
- Every image needs alt text (empty alt only for pure decoration).
- Raw XHTML must be well-formed (closed tags, `<br/>`, escaped `&`).
- Output file names are ASCII (Java-based tools such as EPUBCheck and some uploaders fail on
  others); set `output` to choose one.
