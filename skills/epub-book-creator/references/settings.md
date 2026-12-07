# Settings: keys, values, defaults and auto decisions

The user may give any of these in Arabic, English or French, as `key: value` lines or in prose.
Anything missing is `auto`. Resolve every `auto` before the outline and show the result in the
book card, each auto decision with a one-line reason.

## Request forms the user may send

Minimal (only the title is required):

```
اكتب كتاب: عنوان الكتاب
```

Full form (every line optional except the title):

```
العنوان: …
العنوان الفرعي: تلقائي
المؤلف: …
المجال: تلقائي
نوع الكتاب: تلقائي
اللغة: تلقائي
العمر: للجميع            (أو 6-8 / 9-12 / مراهقون / كبار)
سلسلة: تلقائي            (نعم / لا / تلقائي)
مفصل: متوسط             (نعم / متوسط / لا)
الأسلوب: تلقائي
الرسومات: تلقائي          (بدون / صور أطفال / توضيحية / بيانات / مختلطة)
الغلاف: تلقائي            (أو: ألوان داكنة، رسم، بسيط…)
إضافات: تلقائي            (مسرد، تمارين، أسئلة، ملخصات، مراجع، أنشطة، حلول…)
المراحل: نعم              (نعم = المخطط أولاً ثم مرحلة بمرحلة / لا = دفعة واحدة)
المنصة: عام               (KDP / Google Play / Apple / Kobo / عام)
ملاحظات: …
```

## Keys and aliases

| Canonical key | Arabic | French | Values | Default |
|---|---|---|---|---|
| title | العنوان | titre | text | required |
| subtitle | العنوان الفرعي | sous-titre | text / auto | auto: propose one in the outline |
| author | المؤلف، الكاتب | auteur | name | empty: cover and metadata without author; remind the user once |
| domain | المجال، الموضوع | domaine | free text | from the title |
| book_type | نوع الكتاب، الصنف | type | see list below | from title + domain |
| language | اللغة | langue | BCP-47 code or name | language of the title |
| dialect | اللهجة | — | فصحى / darija / … | فصحى (MSA) for Arabic |
| series | سلسلة | série | yes / no / auto | auto |
| series_name, volumes | اسم السلسلة، عدد الأجزاء | — | text, number | auto when series = yes |
| age | العمر، الفئة العمرية، الجمهور | âge, public | 3-5, 6-8, 9-12, teens, adults, all | auto |
| detail | مفصل، التفصيل، الطول | détaillé | yes / medium / no, or words/pages | medium |
| style | الأسلوب | style | see list below | from book type |
| tone | النبرة | ton | warm, formal, humorous, inspiring, neutral | from style |
| illustrations | الرسومات، الصور | illustrations | none, children, explanatory, data, mixed | from book type |
| extras | إضافات | extras | list | from book type |
| cover | الغلاف | couverture | auto or hints | auto from niche |
| niche | النيتش، التصنيف | niche | key from covers.md | from domain + type |
| staged | المراحل | étapes | yes / no | yes |
| platform | المنصة | plateforme | kdp, google, apple, kobo, generic | generic |
| values | القيم | valeurs | for children: honesty, sharing… | auto for kids books |
| sources | المصادر | sources | none / cite / strict | cite for academic, religious, history, health |
| publisher, isbn, date | الناشر، ردمك، التاريخ | éditeur | text | empty / today |
| digits | الأرقام | — | western (0-9) / arabic-indic (٠-٩) | western for Maghreb, else follow user's writing |
| print | ورقي، النسخة الورقية، طباعة | papier, broché | yes / no: also make the paperback PDFs | ask at the final stage |
| trim | المقاس، القطع | format | 6x9, 5.5x8.5, 8.5x8.5, a5… (`references/print-kdp.md`) | 6x9; kids 8.5x8.5 |
| paper | الورق | papier | white / cream / color / standard-color | cream (literature), white (nonfiction), color (kids) |
| back_cover | الغلاف الخلفي، نبذة | quatrième | 100–180 words in the book's language | write it with the user at the print stage |

## Book types

novel (رواية) · short-stories (قصص قصيرة) · children-story (قصة أطفال، picture book) ·
children-education (كتاب تعليمي للأطفال) · young-adult (يافعين) · guide / how-to (دليل عملي) ·
textbook (كتاب مدرسي) · academic (أكاديمي، بحثي) · reference (مرجع، معجم) · religious (ديني) ·
self-help (تطوير الذات) · business (أعمال) · biography / memoir (سيرة) · history (تاريخ) ·
poetry (شعر) · cookbook (طبخ) · workbook (كراسة تمارين) · language-learning (تعلم لغة) ·
popular-science (تبسيط علوم) · essays (مقالات) · travel (رحلات).

## Styles

scientific (علمي) · popular-science (علمي مبسط) · academic (أكاديمي) · literary (أدبي) ·
narrative (قصصي) · educational (تعليمي) · practical (عملي، خطوة بخطوة) · journalistic (صحفي) ·
conversational (حواري، قريب من القارئ) · religious-educational (دعوي/وعظي تعليمي) ·
inspirational (تحفيزي) · humorous (فكاهي) · technical (تقني).

## Auto decisions

**language** — the script and words of the title. If the request text is in one language and the
title in another, the title wins. Arabic → `ar`, RTL. Persian letters (پ چ ژ گ) → `fa`.

**book_type** — from title words and domain:
- قصة، حكاية، مغامرات + child names / animals / "للأطفال" → children-story
- رواية، or a literary title with no subject keywords → novel
- دليل، كيف، خطوات، أساسيات، للمبتدئين، from zero → guide
- مدخل إلى، مبادئ، مقرر، دروس → textbook (school level) or academic (university level)
- عقيدة، فقه، تفسير، سيرة، حديث → religious
- عادات، نجاح، ثقة، إنتاجية → self-help
- وصفات، مطبخ → cookbook
- otherwise: non-fiction in the domain (guide if practical, popular-science if explanatory).

**age** — children-story → 6-8 (3-5 if the title suggests toddlers: ألوان، أرقام، حروف);
children-education → 8-12; young-adult → 13-17; everything else → all (adults for academic).

**series** (auto) — choose yes when one of these holds, else no:
- the subject is too broad for one book at the chosen detail (e.g. "تعلم البرمجة من الصفر إلى
  الاحتراف", "تاريخ الحضارة الإسلامية", "قصص الأنبياء للأطفال", "السيرة النبوية للأطفال");
- the title implies levels, parts or a recurring hero for children ("مغامرات سمسم");
- the user mentioned levels, parts, a collection or a number of books.
For a series: plan 3–12 volumes with a title and a one-line scope each; volume 1 is written first;
each volume is a separate EPUB with the same series name and a consistent cover.

**detail** — sets the length (table below). `yes` also adds depth: examples, cases, sub-sections.

**style** (auto) — novel → literary · children → narrative (simple, rhythmic) · guide → practical ·
textbook → educational · academic → academic · religious → religious-educational with sources ·
self-help → conversational/inspirational · history → narrative non-fiction · science →
popular-science · business → practical with cases · poetry → literary.

**illustrations** (auto) — children-story → children (every page/spread) · children-education →
children + explanatory · textbook, guide, science → explanatory (+ data where numbers matter) ·
business, finance, health statistics → data · novel, poetry, religious, academic → none (academic
may use data figures) · cookbook → explanatory (or photos the user provides).

**extras** (auto)
- textbook / children-education: learning objectives, key-point boxes, end-of-chapter exercises,
  answer key (appendix), glossary.
- guide / self-help: tips, checklists, chapter summaries, action steps.
- academic: abstract per chapter, references (real only), glossary, index of terms.
- religious: references for every quotation, glossary of terms.
- children-story: 3–5 discussion questions for parents at the end, the moral/value made visible
  through events (not preached).
- novel: none in the text; "about the author" only if the user provides it.
- cookbook: ingredients/steps per recipe, time and servings, index of recipes.

**niche** (cover) — map domain + type to a key in `covers.md`.

## Length targets

Words for the whole book (one volume). Use the middle of the range unless the outline needs more.

| Book type | concise (no) | medium | detailed (yes) | Chapters |
|---|---|---|---|---|
| children-story, age 3-5 | 150–300 | 300–500 | 500–800 | 10–16 pages |
| children-story, age 6-8 | 400–700 | 700–1,200 | 1,200–2,000 | 12–20 pages |
| children-education, 8-12 | 2,000–4,000 | 4,000–8,000 | 8,000–15,000 | 5–10 |
| young-adult / novella | 15,000–25,000 | 25,000–40,000 | 40,000–70,000 | 10–25 |
| novel | 20,000–35,000 | 40,000–60,000 | 60,000–90,000 | 15–30 |
| guide / self-help | 6,000–10,000 | 12,000–20,000 | 25,000–40,000 | 6–12 |
| textbook / academic | 10,000–15,000 | 20,000–35,000 | 40,000–70,000 | 8–15 |
| religious / history | 8,000–12,000 | 15,000–30,000 | 35,000–60,000 | 6–15 |
| cookbook | 20–30 recipes | 40–60 recipes | 80–120 recipes | 5–10 sections |
| poetry | 15–25 poems | 30–50 poems | 60–100 poems | — |

If the user gives pages, assume ~250 words per page (adults) or the page counts above (children).
Long books are why the default flow is staged: write one chapter per stage, saved to files.

## Book card (show this in Stage 1)

```
📘 بطاقة الكتاب
العنوان: …            العنوان الفرعي: …        المؤلف: …
النوع: …              المجال: …               اللغة: … (اتجاه: من اليمين)
الجمهور: …            سلسلة: لا — (سبب قصير)   التفصيل: متوسط (~15,000 كلمة، 8 فصول)
الأسلوب: …            الرسومات: …              الإضافات: …
الغلاف: نيتش … / تخطيط … / ألوان …           المراحل: نعم (… مراحل)
```
