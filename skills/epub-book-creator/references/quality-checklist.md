# Quality checklist (run before delivering)

**Structure**
- [ ] Every chapter in the approved outline exists, in order, with its planned content.
- [ ] Front matter: cover, title page, copyright, contents; back matter as planned (glossary,
      answers, references, questions for parents…).
- [ ] Headings: one `#` per section; `##` for sub-sections; no skipped levels.
- [ ] Length close to the target in the book card (report the actual word count).

**Language**
- [ ] Natural, native writing in the book's language; consistent terms and names (style sheet).
- [ ] Punctuation and digits per the settings; diacritics as the age requires.
- [ ] Reading level matches the age band (sentence length, words, concepts).

**Accuracy**
- [ ] No invented facts, quotations, statistics, references, verses or hadith.
- [ ] Every doubtful point listed for the user under "to verify".
- [ ] Disclaimers where needed (health, legal, financial).

**Images**
- [ ] Every planned image exists, matches its page, and has meaningful alt text.
- [ ] Children's characters look the same across pages.
- [ ] Charts: correct numbers, labels readable, source or "illustrative" noted.

**Cover**
- [ ] Title readable at thumbnail size; no overlaps or cut letters; author spelled right.
- [ ] Genre look matches the niche; series volumes consistent.

**File**
- [ ] `build_epub.py` ran; validation shows 0 errors (EPUBCheck too when available).
- [ ] Metadata: title, author, language, description, subjects, series.
- [ ] RTL books: page progression right-to-left (the builder sets it from the language).
- [ ] Files delivered: `.epub`, `cover.jpg`, `listing.md`.

**Paperback (when made)**
- [ ] `build_print_pdf.py` ran without warnings you have not explained to the user.
- [ ] Looked at the title page, contents (page numbers), a chapter opening, a spread with running
      heads, a footnote page, a figure or table page, and the last page.
- [ ] Guides image: text inside the green safe lines, spine text between the folds, yellow barcode
      zones empty; back cover text readable.
- [ ] Interior and cover built from the same page count; `print-specs.md` delivered with both PDFs.
- [ ] Right-to-left Arabic/Persian book: the user knows KDP does not print it and which printer to use.
