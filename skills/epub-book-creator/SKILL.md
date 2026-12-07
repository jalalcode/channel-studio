---
name: epub-book-creator
description: Write and publish complete EPUB 3 ebooks of any kind (novels, children's picture books, guides, textbooks, academic, religious, self-help, cookbooks, series) in any language including Arabic and other right-to-left scripts, with a professional cover designed for the book's niche, illustrations or data charts, and a store listing. Works from just a title; optional settings (domain, language, series, age, detail, style, illustrations). Default flow is outline first, then stage by stage with the user's approval. Use whenever the user wants an ebook, EPUB, KDP or Kindle book, Google Play or Apple book, or a book series written or packaged, even if they only give a title, e.g. "اكتب كتاب", "أنشئ كتاب epub", "كتاب عن", "قصة أطفال", "سلسلة كتب", "écris un livre", "crée un ebook", "write a book about".
license: Code MIT; bundled fonts SIL Open Font License 1.1 (see assets/fonts)
---

# EPUB Book Creator

Turns a title (and optional settings) into a finished, validated EPUB 3 book: planned, written,
illustrated, with a niche-specific cover, built and checked, plus the text a store listing needs.

The skill works in any agent that can read files and run Python 3 (Claude, ChatGPT with code
interpreter, Gemini CLI, Qwen Code, Codex...). The scripts use only the standard library; Pillow is
used for the JPG cover and PNG charts when installed. With no code execution at all, follow
"Agents without code execution" at the end.

Paths below are relative to this skill's folder (the folder holding this file).

## 1. Read the request

The user may write only a title: `اكتب كتاب: الادخار الذكي للمبتدئين`. Any setting they leave
out is `auto`: decide it yourself with the rules in `references/settings.md`. Settings may be given
in Arabic, English or French; read `references/settings.md` for every key, its values and its
default. The main ones:

| Setting | Values | Default |
|---|---|---|
| العنوان / title | text | required: ask only if missing |
| المجال / domain | free text | auto from the title |
| نوع الكتاب / book_type | novel, children-story, guide, textbook, academic, religious, self-help, poetry, cookbook, biography, workbook, reference... | auto |
| اللغة / language | any (ar, en, fr...) | the title's language |
| سلسلة / series | yes / no / auto | auto |
| العمر / age | e.g. 6-8, teens, adults, all | auto (kids types get an age band; else all) |
| مفصل / detail | yes (detailed) / medium / no (concise) | medium |
| الأسلوب / style | scientific, literary, academic, educational, narrative, practical, journalistic, conversational, religious-educational... | auto from book type |
| الرسومات / illustrations | none, children, explanatory, data, mixed | auto from book type |
| الغلاف / cover | auto, or hints (colors, mood, art yes/no) | auto from the niche |
| المراحل / staged | yes / no | **yes** |
| إضافات / extras | glossary, exercises, quizzes, summaries, references, activities, answer key... | auto from book type |

## 2. The staged workflow (default)

Never write a whole book in one go unless the user set `المراحل: لا` / `staged: no` or said
"دفعة واحدة" / "all at once". Each stage ends with a short question and **waits** for the user.
Keep the state in a project folder so work survives long books, context limits and new sessions.

**Stage 0 — Project and book card.** Create a folder named after the title (ASCII slug) with
`plan.md` copied from `templates/plan.template.md`. Fill the **book card** (بطاقة الكتاب): every
setting with its value, marking each auto decision with a one-line reason.

**Stage 1 — Outline (المخطط). Stop here for approval.** Show the user, in their language:
- the book card;
- 2–3 alternative titles/subtitles (keep theirs first) and the one-sentence promise of the book;
- the chapter plan: chapter titles, 2–4 bullets each, target words per chapter (see the length
  table in `references/settings.md`), and where illustrations, boxes and exercises go;
- for a series: every volume with its title and scope; volume 1 is built first;
- the cover direction (niche, layout, palette) and the stage plan (what each stage will deliver).
Save it in `plan.md`. Ask: «هل أعتمد المخطط؟ يمكنك التعديل بحرية، أو اكتب: تابع».

**Stage 2..N — Writing, one stage at a time.** One stage = one chapter for normal books (2–3 short
chapters may share a stage; a picture book is usually one stage for the text). For each stage:
1. Write the chapter in Markdown into `chapters/NN-slug.md` (format: `references/book-format.md`;
   style and quality rules: `references/writing-guide.md`).
2. Make its illustrations or charts (`references/illustrations.md`).
3. Tick it in `plan.md` and update the style sheet there (names, terms, spellings, voice).
4. Reply with a short summary (title, word count, what is inside, any facts to verify) and ask:
   «تابع للمرحلة التالية؟ أو اكتب تعديلاتك».

**Cover stage.** Make 3 cover variants (`--variants 3`), show the preview sheet, let the user pick
or adjust (see section 4). Can come right after the outline if the user wants it early.

**Final stage — Build and deliver.** Build the EPUB, validate it, fix every error, write
`listing.md`, and hand over the files (section 5).

User commands to honor at any point: «تابع» continue · «عدّل …» revise · «أعد كتابة الفصل N» ·
«أضف فصلاً عن …» · «احذف …» · «غيّر الأسلوب إلى …» · «أكمل الباقي دفعة واحدة» finish without
stopping · «ابنِ الآن» build with what exists · «أين وصلنا؟» show progress from `plan.md`.

When resuming in a new session, read `plan.md` first and continue from the first unticked stage.

## 3. Writing the book

Read `references/writing-guide.md` before writing the first chapter. Essentials:
- Write natively in the book's language (Arabic: Modern Standard Arabic unless a dialect was asked,
  Arabic punctuation ، ؛ ؟, consistent digits). Never translate in your head from English.
- Match the age band exactly: sentence length, vocabulary, concepts, length per page.
- Every chapter delivers what the outline promised; no filler, no repetition between chapters.
- **Never invent facts, quotations, statistics, studies, references, Quran verses or hadith.**
  Quote scripture only when certain of the exact text and reference; use search or library tools
  when the agent has them; otherwise phrase generally and list the point under "to verify" in
  your stage summary.
- Use boxes (tip, definition, example, exercise, summary, warning...) where they help the reader:
  syntax in `references/book-format.md`.

## 4. Cover

```bash
python scripts/make_cover.py --title "…" --subtitle "…" --author "…" --niche <niche> \
  --lang ar --variants 3 --out <project>/cover.jpg        # → cover_v1..3.jpg + cover_preview.jpg
python scripts/make_cover.py --list                      # all niches, layouts, palettes
```

- Pick the niche key from `references/covers.md` (islamic, history, poetry, novel-thriller,
  novel-fantasy, children-story, self-help, business, programming, science, cooking, academic,
  textbook, guide...). Series: pass `--series "name" --number N`; same niche and seed keep every
  volume consistent (`--vary-by-number` gives each volume the next palette).
- Kids books: pass `--age 6-8`. Classic/academic: subtitle and publisher if known.
- If the agent can generate images, make a text-free illustration for the niche (prompt recipes in
  `references/covers.md`) and pass it with `--art art.png`. Never let an image model write the
  title: the script sets all text so Arabic and every script render correctly.
- Look at the preview image yourself before showing it; fix overlaps, cut words or weak contrast.
- Rename the chosen one to `cover.jpg` in the project folder (the builder picks it up).

## 5. Build, validate, deliver

```bash
python scripts/build_epub.py <project>/            # folder with book.json
python scripts/build_epub.py <project>/book.md     # or one Markdown file with front matter
```

- `book.json` lists metadata, settings and the chapter files in order (`templates/book.example.json`).
  A single `book.md` with a front-matter block is also accepted (`templates/book.example.md`): each
  `# heading` starts a chapter.
- The builder writes title page, copyright page, table of contents (nav + NCX), cover page,
  footnotes, series and accessibility metadata, right-to-left page progression for Arabic/Hebrew/
  Persian/Urdu, and draws a cover automatically if none exists.
- It then runs `scripts/validate_epub.py` (built-in checks, plus EPUBCheck when Java and
  `pip install epubcheck` are available). Fix every ERROR and rebuild; do not deliver a book with
  errors.
- Write `listing.md` (template and rules in `references/publishing.md`): description, 7 keywords,
  2–3 store categories, age range, series info, AI-content disclosure note.
- Deliver: the `.epub`, `cover.jpg`, `listing.md`, and a 3–5 line summary (chapters, words,
  images, validation result, anything the user must verify).

## 6. Illustrations and charts

Decide per `references/illustrations.md`:
- **children**: one illustration per page or spread, consistent characters (character sheet in
  `plan.md`), generated images if the agent can make them, else clean flat SVG drawn by you.
- **explanatory**: diagrams, labeled schematics, flow charts, timelines as SVG.
- **data**: `python scripts/make_chart.py spec.json --out <project>/images/name.svg --png`
  (bar, hbar, line, pie, donut; any language). Use the PNG when the book targets Kindle.
- Every image needs real alt text (what it shows and why it matters); put a caption when useful.

## 7. Quality gate before delivering

Run through `references/quality-checklist.md`: structure, language, facts, images, cover at
thumbnail size, validation, metadata. Report what you checked in one line.

## Agents without code execution

If you cannot run Python (plain chat), still follow the staged workflow, then output the whole
book as one `book.md` (front matter + chapters, format in `references/book-format.md`) in a code
block or canvas, with charts as SVG code blocks. Tell the user to build it on any computer with
Python 3: `python scripts/build_epub.py book.md` (the skill folder holds everything else). Ready
prompts for such platforms are in `platforms/`.
