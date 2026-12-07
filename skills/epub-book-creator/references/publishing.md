# Store listing and publishing notes

Write `listing.md` in the project folder at the final stage, in the book's language (and English
too if the user sells internationally).

## listing.md template

```markdown
# <العنوان> — <العنوان الفرعي>

**المؤلف:** …            **السلسلة:** … (الجزء N)        **اللغة:** …
**الفئة العمرية:** …       **عدد الكلمات:** ~…          **عدد الصفحات التقريبي:** …

## الوصف (للمتجر)
<150–250 words. First line = the hook (a question, promise or striking scene). Then 3–5 bullets
of what the reader gets (non-fiction) or the premise and stakes without spoilers (fiction).
End with who the book is for. No claims you cannot support, no "bestseller".>

## الكلمات المفتاحية (7)
1. … (phrases readers actually search, 2–4 words each; not the title, not competitor names)

## التصنيفات المقترحة
- <2–3 store categories, most specific possible, e.g. "Juvenile Fiction / Religious / Islamic",
  "Business & Economics / Personal Finance / Budgeting">

## معلومات النشر
- ISBN: (optional for ebooks on KDP and Google Play; required by some other stores)
- الإفصاح عن الذكاء الاصطناعي: …
- الملفات: <book>.epub · cover.jpg (1600×2560)
```

## Store notes

- **Amazon KDP**: upload the EPUB directly; cover JPG, ideal 1600×2560 px. KDP asks whether text,
  images or translations are AI-generated: tell the user to answer honestly (AI-generated content
  must be disclosed; AI-assisted editing of their own text need not). Up to 7 keywords and up to
  3 categories. Fixed-layout picture books may look better made with Kindle Kids' Book Creator;
  a reflowable EPUB with one image per page works for simple books.
- **Google Play Books**: EPUB with a cover image; description in plain text; set language and
  series name (the builder writes series metadata).
- **Apple Books**: requires an EPUB that passes EPUBCheck; cover at least 1400 px on the short
  side (ours: 1600). Arabic is supported with right-to-left page progression.
- **Kobo / Draft2Digital / others**: EPUB 3 passing EPUBCheck; same cover.

## Paperback (print on demand)

Make it with `scripts/build_print_pdf.py` and follow `references/print-kdp.md`: interior PDF,
full-wrap cover PDF, `print-specs.md` with the exact KDP choices (ink and paper, trim, bleed).
The paperback needs its own ISBN (KDP gives one free); keep title, subtitle, author and series
identical to the ebook so Amazon links the two formats on one product page. Arabic and Persian
paperbacks are not available on KDP at present (ebook only); Hebrew and Yiddish are, with
right-to-left reading direction. Add to `listing.md` under معلومات النشر: trim, paper, page count.

## Series

- Same series name spelled identically in every volume; numbers 1, 2, 3…
- Covers consistent (same niche, layout, fonts; `--vary-by-number` for a palette per volume).
- Back matter of each volume may list the other volumes (`# في هذه السلسلة {type=afterword}`).

## Rights

- The user owns the text they publish; remind them that facts marked "to verify" are their
  responsibility before publishing.
- Bundled fonts are under the SIL Open Font License: embedding them in the EPUB and using them on
  covers is allowed.
