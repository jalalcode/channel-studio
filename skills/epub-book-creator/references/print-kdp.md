# Paperback (print PDF) for Amazon KDP and other print-on-demand services

`scripts/build_print_pdf.py` turns the same book source as the EPUB (book.md or a folder with
book.json) into the two files a print-on-demand service asks for: the **interior PDF** and the
**full-wrap cover PDF** (back + spine + front). Read this before making a paperback.

## 1. What to ask or decide

| Setting (book.json / front matter) | Values | Auto choice |
|---|---|---|
| `trim` | 6x9, 5x8, 5.5x8.5, 6.14x9.21, 7x10, 8x10, 8.5x11, 8.5x8.5, 8.25x8.25, a4, a5, 15x23cm… | 6x9; children's picture books 8.5x8.5 |
| `paper` | white, cream, color (premium color), standard-color | cream for literature/novels (theme classic), white for nonfiction, color for kids |
| `bleed` | true / false | false (true only when art must run off the page edge) |
| `back_cover` | the back-cover text (blank line between paragraphs; `\n` works in front matter) | falls back to `description` |
| `tagline` | one hook line at the top of the back cover | the title |
| `author_bio` | 1–3 sentences | none |
| `isbn_print` | the paperback ISBN (never the ebook's) | none: KDP can give a free one |
| `cover_variant` | which of the 3 cover variants the user chose | 1 |
| `print_font_size` | points | 11 (10.5 small trims, 12 large); +2 for Arabic script; kids 15–17 |
| `chapter_start` | recto (right-hand page) / any | recto; kids: any |
| `print_toc`, `print_toc_depth` | true/false, 1/2 | on (off for kids); depth 2 for nonfiction, cut to 1 when long |
| `digits` | decimal / arabic-indic | decimal (page numbers and footnote numbers) |
| `running_heads` | true/false | true (false for kids) |
| `barcode_image`, `barcode_side` | your own ISBN barcode image; outer / spine | none: KDP adds the barcode |
| `print_css` | extra CSS for the print layout only | none |

Command-line options win over the file: `--trim`, `--paper`, `--bleed/--no-bleed`,
`--font-size`, `--inside`, `--pages`, `--interior-only`, `--cover-only`, `--keep-html`, `--out-dir`.

Choosing:
- **Novels, literature, religion, history:** 5.5x8.5 or 6x9, cream paper.
- **Guides, self-help, business, textbooks:** 6x9 (or 7x10 for workbooks), white paper.
- **Picture books:** 8.5x8.5 or 8x10, premium color. Standard color needs at least 72 pages on KDP.
- **Workbooks, activity and A4-style books:** 8.5x11, white.
- Black-and-white interiors print pictures in gray: say so when the book has color images.

## 2. What the script does (the KDP rules it applies)

| Rule | Value used | Source |
|---|---|---|
| Inside (gutter) margin by page count | 24–150: 0.375 in · 151–300: 0.5 · 301–500: 0.625 · 501–700: 0.75 · 701–828: 0.875 (the script uses at least outside + 0.15 in, and lays the book out again until margin and page count agree) | KDP "Set Trim Size, Bleed, and Margins" |
| Outside, top, bottom margins | KDP minimum 0.25 in (0.375 in with bleed); the script uses 0.5–0.85 in for a book-like page | same |
| Bleed page size | trim + 0.125 in wide, + 0.25 in high; bleed only on the outer edges | same |
| Page count | at least 24, even, at most 828 (depends on trim and ink) | same |
| Spine width | pages × 0.002252 in (white) · 0.0025 (cream) · 0.002347 (premium color) · 0.002252 (standard color) | KDP "Create a Paperback Cover" / cover calculator |
| Cover size | 0.125 + back + spine + front + 0.125 in wide; trim height + 0.25 in high; 300 dpi | same |
| Spine text | only from 80 pages, with 0.0625 in clear on each side | same |
| Barcode | 2 x 1.2 in, at least 0.25 in from trim and spine, solid white background (KDP adds it free) | KDP "Barcodes" |
| Fonts | all embedded (WeasyPrint embeds subsets) | KDP "Paperback Submission Guidelines" |

Layout: mirrored margins (`@page :left / :right`), title page, copyright page, dedication,
contents with page numbers and dot leaders, chapters on right-hand pages (blank left page added
when needed), part pages, running heads (book title on left-hand pages, chapter title on
right-hand pages; none on chapter openings and blank pages), page numbers from 1 at the first
chapter or introduction, footnotes at the foot of the page, figures and boxes kept whole. Under 24
pages it adds ruled "Notes" pages (kids: "Draw here" frames) and warns: better to add real content.

The cover: the front is the book's cover design (same niche, palette and variant as the ebook
cover) drawn again at 300 dpi for the trim size, so type stays sharp; the back and spine use the
same artwork blurred and toned, with the tagline, back-cover text, author bio, publisher; the
spine carries title and author with the tops of the letters toward the front cover. Text colors
are checked for contrast against the back background.

**Barcode corner:** KDP's help pages disagree (the paperback cover page says the lower left of the
back cover, the low-content and hardcover pages say lower right). The script keeps **both** lower
corners free of text, so KDP's barcode fits wherever it goes. With your own barcode image
(`barcode_image`), it is placed in the outer corner (or `barcode_side: spine`) on a white box;
then tell KDP the cover already includes a barcode.

## 3. Run it

```bash
pip install weasyprint pypdf pillow
python scripts/build_print_pdf.py <project>/                  # interior + cover, settings from book.json
python scripts/build_print_pdf.py <project>/book.md --trim 5.5x8.5 --paper cream
python scripts/build_print_pdf.py <project>/ --cover-only --pages 212
python scripts/build_print_pdf.py --sizes
```

Output in `<project>/print/`: `<name>-interior.pdf`, `<name>-cover.pdf`,
`<name>-cover-guides.png` (red = trim, blue = spine folds, green = 0.25 in safe area, yellow =
barcode zones; for checking only), `print-specs.md` (all numbers and the KDP choices).

Installing WeasyPrint:
- Linux, Colab, most cloud sandboxes: `pip install weasyprint` (needs the Pango library, present on
  most systems; on Debian/Ubuntu `apt-get install -y libpango-1.0-0 libpangoft2-1.0-0`).
- macOS: `brew install weasyprint` or `pip install weasyprint` after `brew install pango`.
- Windows: the simplest is the standalone `weasyprint.exe` from the WeasyPrint releases on GitHub
  (put it on PATH: the script calls it), or `pip install weasyprint` after installing GTK/Pango
  (see WeasyPrint's installation page), or run the command in Google Colab.
- Without WeasyPrint the script still writes the print HTML (`print/print-html/`) and stops with
  instructions; the cover needs the page count (`--pages N`).

## 4. Check before delivering

1. Open or render a few interior pages (`pdftoppm -r 50 -f 1 -l 12 -png interior.pdf pg`): title
   page, contents (page numbers right?), a chapter opening, a spread with running heads, a page with
   a footnote, a table or figure, the last page.
2. Look at the guides image: nothing important outside the green lines, spine text inside the
   folds, nothing in the yellow zones.
3. Read the "To check" list in `print-specs.md` (low-resolution images, gray pictures, added pages).
4. Rebuild both files after any change: the page count drives the gutter and the spine width.

## 5. Upload on KDP (paperback)

1. Bookshelf → Create → Paperback. Details as for the ebook (same title, subtitle, author, series).
2. Content: Print ISBN (free KDP ISBN or your own, different from the ebook); ink and paper,
   trim size and bleed exactly as in `print-specs.md`; cover finish (matte suits novels, glossy suits
   kids and nonfiction).
3. Manuscript: upload the interior PDF. Cover: "Upload a cover you already have" → the cover PDF.
4. Launch Previewer, check every page and the cover; fix flagged issues and rebuild.
5. AI-generated content question: answer honestly. Order a printed proof for a first book.

Common Previewer messages: "text outside margins" (an image or table too wide: make it smaller or
use `--inside` / a larger trim), "page count mismatch / spine" (cover built for another page count:
rebuild the cover), "fonts not embedded" (do not edit the PDF in other tools; rebuild), "low
resolution images" (use images of at least text-width × 300 px, or SVG).

## 6. Right-to-left books (Arabic, Hebrew, Persian, Urdu)

The PDFs are made for right-to-left reading: page 1 is a left-hand page, the binding is on the
right, and on the cover the front is left of the spine and the back right of it, which is the
layout KDP asks for when the reading direction is right to left.

- **Hebrew and Yiddish:** KDP prints right-to-left paperbacks. Choose right-to-left reading
  direction when you set up the paperback, upload the interior as PDF; standard color may not be
  offered for these languages.
- **Arabic and Persian (and Urdu):** KDP's help says paperback publishing is **not currently
  available for Arabic**, and lists Arabic and Persian as ebook-only. Check KDP's language pages in
  case this changes. Until then use a printer that offers right-to-left binding, such as
  IngramSpark / Lightning Source, or a local printer: send both PDFs, say the book is bound on the
  right, and rebuild with their trim size, paper and page count (`--trim`, `--paper`, `--pages`)
  if their specifications differ from KDP's.

## Sources

- KDP, Set Trim Size, Bleed, and Margins: https://kdp.amazon.com/en_US/help/topic/GVBQ3CMEQW3W2VL6
- KDP, Create a Paperback Cover: https://kdp.amazon.com/en_US/help/topic/G201953020
- KDP, Barcodes: https://kdp.amazon.com/en_US/help/topic/G5HDYGP4BXLX4RUW
- KDP, Low-Content Books (barcode lower right): https://kdp.amazon.com/en_US/help/topic/GGE5T76TWKA85DJM
- KDP, Paperback Submission Guidelines: https://kdp.amazon.com/en_US/help/topic/G201857950
- KDP, Arabic (paperback not available): https://kdp.amazon.com/en_US/help/topic/GUQT4C8J6RR6V8TY
- KDP, Book Supported Languages: https://kdp.amazon.com/en_US/help/topic/G200673300
- KDP, Publishing in Hebrew, Persian, and Yiddish: https://kdp.amazon.com/en_US/help/topic/GML3FXP998V8WS4U
- KDP, Language & Reading direction (right-to-left cover layout): https://kdp.amazon.com/en_US/help/topic/GQSHRFWZ5CEY7XAC
- KDP cover calculator: https://kdp.amazon.com/cover-calculator
