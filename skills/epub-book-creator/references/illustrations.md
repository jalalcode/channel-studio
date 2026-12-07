# Illustrations, diagrams and charts

Decide the image plan in the outline: what kind, how many, where. All images go in
`<project>/images/` and are referenced from the chapter Markdown.

## Which method, by what the agent can do

1. **Agent can generate images** (ChatGPT image generation, Gemini image models, an image MCP
   tool…): generate raster illustrations, save them as PNG/JPG, ~1600 px on the long side.
2. **Agent cannot generate images**: draw clean flat **SVG** yourself (simple shapes, 4–6 colors,
   thick outlines, no tiny details). SVG is a core EPUB 3 format; readers draw it sharply at any
   size. For Kindle-first books, convert SVG to PNG if a converter is available
   (`rsvg-convert`, `cairosvg`, `inkscape`, or a headless browser screenshot).
3. **Neither is possible / user prefers**: build the book without images and write
   `images/PROMPTS.md` with one prompt per planned image so the user can make them later. Never
   ship a book with placeholder boxes.

## Children's illustrations

- **Character sheet first** (in `plan.md`): for each character, a fixed description reused word
  for word in every prompt: species/age, body, face, hair, clothes with colors, one signature item.
- **Style line**, also fixed: e.g. "soft watercolor and colored pencil, warm pastel palette, rounded
  shapes, gentle light, white background edges".
- One illustration per page or spread; the picture shows what the text says on that page,
  plus one small detail the child can discover.
- Prompt template: `[style line]. [character sheet of who appears], [action + emotion], in
  [setting], [time of day]. Vertical 4:5 composition, space at the bottom for text, no text, no
  letters.`
- Culture and values: modest clothing when the audience expects it; never depict prophets.
- Alt text describes the scene for a child who cannot see it: who, doing what, feeling what.

## Explanatory figures (textbooks, guides, science, history)

Draw as SVG directly in a file (`images/fig-03-water-cycle.svg`) and reference it as a figure:

- diagram with labels, process/flow chart, cycle, timeline, comparison table-graphic, simple map,
  step-by-step panels, anatomy of an object.
- Width 1200, height to fit; `viewBox` set; font-family `sans-serif`; labels in the book's
  language; for Arabic labels add `direction="rtl"` on `<text>` and anchor at the right edge
  (`text-anchor="start"` with `direction="rtl"` means the right edge).
- High contrast, 2–3 accent colors, arrows with markers, at least 22 px text.
- Keep text in SVG real text (not paths) so readers can read and enlarge it.

Minimal SVG skeleton:

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 600" width="1200" height="600" font-family="sans-serif">
  <rect width="1200" height="600" fill="#ffffff"/>
  <defs><marker id="arr" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto">
    <path d="M0,0 L12,6 L0,12 z" fill="#2B59C3"/></marker></defs>
  <rect x="80" y="240" width="260" height="120" rx="18" fill="#EEF1FA" stroke="#2B59C3" stroke-width="4"/>
  <text x="210" y="310" font-size="34" text-anchor="middle" fill="#1F2430">الخطوة 1</text>
  <line x1="340" y1="300" x2="470" y2="300" stroke="#2B59C3" stroke-width="5" marker-end="url(#arr)"/>
</svg>
```

## Data charts

`python scripts/make_chart.py spec.json --out <project>/images/chart.svg --png`

```json
{"type": "bar", "title": "نمو المدخرات", "lang": "ar", "unit": "درهم",
 "labels": ["يناير", "فبراير", "مارس"],
 "series": [{"name": "2025", "values": [200, 350, 500]},
            {"name": "2026", "values": [300, 520, 760]}]}
```

Types: `bar` (grouped when several series), `hbar` (long labels), `line` (trends), `pie`,
`donut` (`"center": "1000 درهم"` label). RTL languages put the first category on the right.
Use real data the user gave or well-known public figures you are sure of; say where numbers
come from in the caption ("المصدر: …") or mark the chart as illustrative.

Tables of numbers are often better than charts for small data: use a Markdown table.

## Placement and captions

```markdown
![وصف ما تعرضه الصورة ولماذا يهم](images/fig-02.svg "الشكل 2: عنوان الشكل")
```

- Number figures per book (الشكل 1، 2…) in non-fiction; no captions in picture books or novels.
- Keep images near the text that mentions them; never two large images in a row without text,
  except in picture books.
- File names ASCII, lowercase, with hyphens.
