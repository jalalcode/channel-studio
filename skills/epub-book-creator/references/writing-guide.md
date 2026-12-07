# Writing guide

Read before writing the first chapter; re-read the section for the book type when unsure.

## Rules for every book

1. **Write natively** in the book's language, for its readers' culture. Names, examples, money,
   food, places and holidays fit the reader (a Moroccan reader gets dirhams and Moroccan cities
   unless the book is about elsewhere).
2. **Keep the promise of the outline.** Each chapter covers its bullets, in that order, and stops.
   No padding, no "in this chapter we will…" openings, no repeated conclusions.
3. **One voice.** Keep person (أنت / نحن), tense, terminology and spelling identical across
   chapters. Record decisions in the style sheet in `plan.md` and follow it.
4. **Concrete beats abstract.** An example, a scene, a number or a short case every few paragraphs.
5. **Paragraphs** of 2–5 sentences for adults, 1–3 for children; headings every 300–700 words in
   non-fiction.
6. **Accuracy.** Never invent: facts, dates, statistics, studies, quotations, book titles, URLs,
   Quran verses, hadith, or sayings of scholars. If a tool for search or a library is available,
   use it and cite. If not, state only what you are certain of, phrase the rest generally, and list
   each doubtful point under "to verify" in the stage summary. Medical, legal and financial books
   carry a short disclaimer in the introduction.
7. **Originality.** Do not copy text from existing books; quote briefly and attribute.
8. **Inclusive and kind**: no stereotypes; respectful of religions and cultures.

## Arabic specifics

- Modern Standard Arabic (فصحى) unless another register was asked. Plain, modern sentences for
  general readers; classical register only for heritage or literary books that call for it.
- Arabic punctuation: ، ؛ ؟ and « » for quotes; no space before punctuation, one after.
- Digits: follow the setting (Western 0-9 by default for the Maghreb, otherwise follow the user).
- Tashkeel (diacritics): full for ages 3-8 and for Quran; partial (only to remove ambiguity) for
  9-12; none otherwise except Quran and poetry.
- Quran: exact text, in ﴿ ﴾ with [السورة: الآية] after it. Hadith: text, source (البخاري، مسلم…)
  and grading only when known for sure.
- Avoid literal calques from English ("يلعب دورًا" overuse, "قام بـ" + noun); prefer verbs.
- Gender agreement and numbers (العدد والمعدود) checked in every chapter.

## By book type

### Children's picture book (3-8)
- One idea per page; 1–3 short sentences per page (3-5: 5–15 words; 6-8: 15–40 words).
- Format each page as its own section: an illustration line, then the text. Use `\pagebreak`
  between pages, or one `## ` per page if the book has short scenes.
- Story shape: a likable hero with a clear wish → a problem → 2–3 tries that fail or teach →
  resolution by the hero's own action → a warm ending. The value shows through events.
- Rhythm and repetition help ("وطرق الباب: طق، طق، طق!"). Sounds, colors, numbers.
- Last page or back matter: 3–5 questions for parents and child.
- Theme `kids` (front matter `theme: kids`).

### Children's education (8-12)
- Hook (question or tiny story) → explanation in small steps → example → activity → recap box.
- Define every new word the first time (definition box or glossary).

### Novel / short stories
- Before chapter 1, add to `plan.md`: premise, theme, point of view, tense, character bible
  (name, age, look, want, fear, voice), setting notes, chapter-by-chapter beats.
- Every chapter: a goal, an obstacle, a change; end on a question or a turn.
- Show through action and dialogue; dialogue in Arabic with « » or a dash, consistently.
- Scene breaks with `---`. No chapter summaries or morals.

### Guide / how-to / self-help
- Chapter shape: the reader's problem → why it happens → the method in numbered steps → an
  example → common mistakes (warning box) → a one-week action (exercise box) → summary box.
- Speak to the reader as أنت; short, active sentences; checklists welcome.

### Textbook
- Objectives box at the start of each chapter; sections that build on each other; worked
  examples; practice questions graded from easy to hard; answers in an appendix (`type=appendix`).
- Keep notation and terms identical everywhere; glossary at the end.

### Academic
- Formal register, precise terms, an abstract box per chapter, argument → evidence → discussion.
- Citations: author–date in the text, full references in a bibliography section
  (`# المراجع {type=bibliography}`). Only real references you are sure of; otherwise say a
  reference is needed and list it under "to verify".
- Footnotes (`[^n]`) for side remarks and sources.

### Religious
- Accuracy first: exact quotations with references; mention differing scholarly opinions fairly
  where they exist; avoid issuing fatwas — point to qualified scholars for personal rulings.
- Clear structure: definition → evidence → explanation → benefits/lessons.
- Children's religious stories (prophets, companions): only authentic events, no invented
  dialogue attributed to the Prophet ﷺ or companions; never depict prophets in illustrations.

### History / biography
- Chronological spine with dates; separate established facts from debated ones; timelines and
  maps as explanatory figures.

### Popular science / health
- Start from an everyday question; one concept per section; analogies; a "myth vs fact" box;
  health books add "consult a professional" notes.

### Cookbook
- Per recipe: short intro, servings, prep/cook time, ingredients list (metric), numbered steps,
  tip box. Group recipes in sections; index of recipes at the end.

### Poetry
- One poem per section (`## ` title) or per page; preserve line breaks with two trailing spaces
  or `\` at line end; for Arabic classical meters keep each verse's two halves on one line
  separated by a few spaces, or as two lines.

## Chapter file skeleton (non-fiction)

```markdown
# الفصل الثالث: عنوان الفصل

:::objectives في هذا الفصل
- …
:::

فقرة افتتاحية تشد القارئ (سؤال، مشهد، رقم).

## عنوان فرعي

…

:::example مثال
…
:::

:::summary الخلاصة
- …
:::
```
