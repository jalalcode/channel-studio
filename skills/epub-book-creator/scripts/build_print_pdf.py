#!/usr/bin/env python3
"""Paperback PDFs for print on demand: Amazon KDP, IngramSpark, Lulu or a local printer.

    python build_print_pdf.py book.md                          # 6 x 9 in: interior + full-wrap cover
    python build_print_pdf.py my-book/ --trim 5.5x8.5 --paper cream
    python build_print_pdf.py my-book/ --cover-only --pages 212    # cover for a known page count
    python build_print_pdf.py --sizes                          # trim sizes and paper types

Reads the same book.md or book folder as build_epub.py and writes into <book folder>/print/:

  <name>-interior.pdf      every page of the book: mirrored margins with the gutter the page count
                           needs, chapters on right-hand pages, running heads, page numbers, a table
                           of contents with page numbers, footnotes at the foot of the page, fonts
                           embedded, even page count, at least 24 pages
  <name>-cover.pdf         one page: back + spine + front with 0.125 in bleed, 300 dpi; spine
                           width from the page count and paper; spine text from 80 pages
  <name>-cover-guides.png  the cover with trim, fold, safe-area and barcode lines (do not upload)
  print-specs.md           sizes, page count, spine width and the settings to choose when uploading

Settings (book.json keys or front matter; options on the command line win):
  trim          6x9 (default; kids books 8.5x8.5), any KDP size, a4, a5, or e.g. 15x23cm
  paper         white | cream | color (premium color) | standard-color   (spine thickness)
  bleed         true for pictures that run off the page edge (kids books)
  back_cover    text for the back cover (falls back to description); tagline, author_bio
  isbn_print    the paperback ISBN (never the ebook one); KDP can give one for free
  print_font_size, chapter_start (recto | any), print_toc (true/false), print_toc_depth (1/2),
  digits (decimal | arabic-indic), cover_variant (the cover variant chosen, 1-3), print_css,
  barcode_image + barcode_side (outer | spine) to print your own ISBN barcode

Interior needs WeasyPrint (pip install weasyprint; on Windows, the weasyprint.exe from the
project's GitHub releases also works). Cover needs Pillow. Without WeasyPrint the script still
writes the print HTML and the cover, and says how to finish.

Right-to-left books (Arabic, Hebrew, Persian, Urdu) come out bound on the right: page 1 is a
left-hand page and the front cover sits left of the spine, the layout KDP asks for when the reading
direction is right to left. KDP prints right-to-left paperbacks in Hebrew and Yiddish, but not in
Arabic or Persian at present (ebook only); print those with a printer that offers right-to-left
binding.
"""
from __future__ import annotations

import argparse
import html
import logging
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
FONTS = SKILL / "assets" / "fonts"
sys.path.insert(0, str(HERE))
import build_epub as be  # noqa: E402

# ------------------------------------------------------------------ printer facts (KDP help pages)

KDP_TRIMS = ["5x8", "5.06x7.81", "5.25x8", "5.5x8.5", "6x9", "6.14x9.21", "6.69x9.61", "7x10", "7.44x9.69",
             "7.5x9.25", "8x10", "8.25x6", "8.25x8.25", "8.5x8.5", "8.5x11", "8.27x11.69"]
TRIM_ALIASES = {"a4": "8.27x11.69", "a5": "5.83x8.27", "b5": "6.93x9.84", "letter": "8.5x11", "digest": "5.5x8.5",
                "trade": "6x9", "square": "8.5x8.5"}
# inches of paper per page (spine width = pages x this)
PAPER = {"white": 0.002252, "cream": 0.0025, "color": 0.002347, "standard-color": 0.002252}
PAPER_ALIASES = {"premium-color": "color", "premium": "color", "colour": "color", "standard": "standard-color",
                 "أبيض": "white", "ابيض": "white", "كريمي": "cream", "ملون": "color", "blanc": "white", "crème": "cream",
                 "couleur": "color"}
PAPER_NAMES = {"white": "Black & white interior with white paper", "cream": "Black & white interior with cream paper",
               "color": "Premium color interior with white paper", "standard-color": "Standard color interior with white paper"}
BLEED = 0.125
MIN_PAGES, MAX_PAGES = 24, 828
SPINE_TEXT_MIN_PAGES = 80        # KDP: spine text only for books of more than 79 pages
BARCODE = (2.0, 1.2)             # inches, kept free on the back cover for the ISBN barcode
KDP_RTL_PRINT = {"he", "yi"}     # right-to-left paperback languages KDP prints (Arabic, Persian: ebook only)


def kdp_inside_margin(pages: int) -> float:
    """Minimum inside (gutter) margin for a page count."""
    for limit, margin in ((150, 0.375), (300, 0.5), (500, 0.625), (700, 0.75)):
        if pages <= limit:
            return margin
    return 0.875


def parse_trim(value: str) -> tuple[float, float]:
    s = str(value).strip().lower().replace("″", "").replace('"', "").replace("×", "x").replace("*", "x").replace(" ", "")
    s = TRIM_ALIASES.get(s, s)
    unit = 1.0
    for suffix, factor in (("cm", 1 / 2.54), ("mm", 1 / 25.4), ("in", 1.0)):
        if s.endswith(suffix):
            s, unit = s[: -len(suffix)], factor
            break
    m = re.fullmatch(r"(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)", s)
    if not m:
        sys.exit(f"Trim size not understood: {value}  (examples: 6x9, 5.5x8.5, a5, 15x23cm)")
    return round(float(m.group(1)) * unit, 3), round(float(m.group(2)) * unit, 3)


def trim_label(w: float, h: float) -> str:
    return f"{w:g} x {h:g} in ({w * 2.54:.2f} x {h * 2.54:.2f} cm)"


def is_kdp_trim(w: float, h: float) -> bool:
    return any(abs(w - a) < 0.011 and abs(h - b) < 0.011 for a, b in (map(float, t.split("x")) for t in KDP_TRIMS))


PRINT_LABELS = {
    "ar": dict(notes="ملاحظات", draw="ارسم هنا"),
    "en": dict(notes="Notes", draw="Draw here"),
    "fr": dict(notes="Notes", draw="Dessine ici"),
    "es": dict(notes="Notas", draw="Dibuja aquí"),
    "de": dict(notes="Notizen", draw="Hier malen"),
    "tr": dict(notes="Notlar", draw="Buraya çiz"),
    "id": dict(notes="Catatan", draw="Gambar di sini"),
}

# family: [(file, weight, style)]
FONT_FACES = {
    "Amiri": [("Amiri-Regular.ttf", "normal", "normal"), ("Amiri-Bold.ttf", "bold", "normal")],
    "Crimson Text": [("CrimsonText-Regular.ttf", "normal", "normal"), ("CrimsonText-Italic.ttf", "normal", "italic"),
                     ("CrimsonText-Bold.ttf", "bold", "normal"), ("CrimsonText-BoldItalic.ttf", "bold", "italic")],
    "Readex Pro": [("ReadexPro-Medium.ttf", "normal", "normal"), ("ReadexPro-Bold.ttf", "bold", "normal")],
    "Playfair Display": [("PlayfairDisplay-Variable.ttf", "normal", "normal")],
    "Baloo Bhaijaan 2": [("BalooBhaijaan2-Variable.ttf", "normal", "normal")],
}
# theme: (body latin, body arabic, headings latin, headings arabic)
THEME_FONTS = {
    "classic": ("Crimson Text", "Amiri", "Playfair Display", "Amiri"),
    "kids": ("Baloo Bhaijaan 2", "Baloo Bhaijaan 2", "Baloo Bhaijaan 2", "Baloo Bhaijaan 2"),
    "default": ("Crimson Text", "Amiri", "Readex Pro", "Readex Pro"),
}


def css_str(s: str) -> str:
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


# ------------------------------------------------------------------ settings

class Spec:
    """Everything decided about the paperback: size, paper, margins, type."""

    def __init__(self, book: dict, a):
        self.title = book.get("title") or "Untitled"
        self.lang = book.get("language") or book.get("lang") or ""
        if not self.lang:
            import textshape
            self.lang = textshape.guess_lang(self.title)
        self.rtl = be.lang_base(self.lang) in be.RTL_LANGS
        if book.get("direction") in ("rtl", "ltr"):
            self.rtl = book["direction"] == "rtl"
        self.direction = "rtl" if self.rtl else "ltr"
        self.arabic_script = be.lang_base(self.lang) in {"ar", "fa", "ur", "ps", "sd", "ug", "ckb"}
        self.theme = book.get("theme") or "default"
        kids = self.theme == "kids"
        self.trim_w, self.trim_h = parse_trim(a.trim or book.get("trim") or ("8.5x8.5" if kids else "6x9"))
        paper = str(a.paper or book.get("paper") or ("color" if kids else "cream" if self.theme == "classic" else "white")).lower()
        self.paper = PAPER_ALIASES.get(paper, paper)
        if self.paper not in PAPER:
            sys.exit(f"Paper not understood: {paper}  (white, cream, color, standard-color)")
        self.bleed = bool(a.bleed if a.bleed is not None else book.get("bleed", False))
        self.page_w = self.trim_w + (BLEED if self.bleed else 0)
        self.page_h = self.trim_h + (2 * BLEED if self.bleed else 0)
        w = self.trim_w
        self.outside, self.top, self.bottom = (0.5, 0.6, 0.65) if w < 5.6 else (0.6, 0.7, 0.75) if w < 7 else (0.7, 0.75, 0.85)
        if kids:
            self.outside, self.top, self.bottom = self.outside + 0.1, self.top + 0.05, self.bottom + 0.05
        pt = 10.5 if w < 5.6 else 11 if w < 7 else 12
        if kids:
            pt = 15 if w < 7 else 17
        if self.arabic_script:
            pt += 2
        self.font_pt = float(a.font_size or book.get("print_font_size") or pt)
        self.line_height = (1.85 if kids else 1.75) if self.arabic_script else (1.55 if kids else 1.42)
        bl, ba, hl, ha = THEME_FONTS.get(self.theme, THEME_FONTS["default"])
        self.body_stack = f'"{ba}", "{bl}", serif' if self.arabic_script else f'"{bl}", "{ba}", serif'
        self.head_stack = f'"{ha}", "{hl}", sans-serif' if self.arabic_script else f'"{hl}", "{ha}", sans-serif'
        chapter_start = str(book.get("chapter_start") or ("any" if kids else "recto")).lower()
        self.recto_chapters = chapter_start not in ("any", "page", "next")
        self.running_heads = bool(book.get("running_heads", not kids))
        self.digits = book.get("digits") or "decimal"
        if self.digits not in ("decimal", "arabic-indic", "persian", "devanagari"):
            self.digits = "decimal"
        self.toc = book.get("print_toc", book.get("toc", not kids))
        self.toc_depth = int(book.get("print_toc_depth") or (1 if self.theme in ("kids", "classic") else 2))
        self.fixed_inside = a.inside or book.get("inside_margin")

    def inside_for(self, pages: int) -> float:
        if self.fixed_inside:
            return max(float(self.fixed_inside), kdp_inside_margin(pages))
        return round(max(kdp_inside_margin(pages), self.outside + 0.15), 3)

    @property
    def text_w(self):
        return self.trim_w - self.outside - self.inside

    @property
    def text_h(self):
        return self.trim_h - self.top - self.bottom


# ------------------------------------------------------------------ interior HTML

def font_faces_css() -> str:
    out = []
    for fam, faces in FONT_FACES.items():
        for file, weight, style in faces:
            path = FONTS / file
            if path.exists():
                out.append(f'@font-face {{ font-family: "{fam}"; src: url("{path.as_uri()}"); '
                           f'font-weight: {weight}; font-style: {style}; }}')
    return "\n".join(out)


def print_notes(body_html: str, conv) -> str:
    """EPUB endnotes -> footnotes at the foot of the page (float: footnote)."""
    body_html = re.sub(r'\n?<section class="footnotes".*?</section>', "", body_html, flags=re.S)
    prefix = re.escape(conv.sec_id) + "-fn-"

    def ref(m):
        key = html.unescape(m.group(1))
        return f'<span class="fn">{conv.inline(conv.notes.get(key, ""))}</span>'

    return re.sub(r'<a epub:type="noteref"[^>]*href="#' + prefix + r'([^"]+)"><sup>\d+</sup></a>', ref, body_html)


_SVG_TEXT_OPEN = re.compile(r"<(text|tspan|textPath)\b([^>]*?)(/?)>")
_LRO, _PDF = "‭", "‬"


def print_svg(svg: str) -> str:
    """Copy of an SVG whose right-to-left text WeasyPrint draws correctly.

    WeasyPrint's SVG renderer lays text out on its own and can draw Arabic and Hebrew letters in
    reverse order. Text with right-to-left letters is handed over already shaped and in visual
    order, held left to right (LRO ... PDF); direction="rtl" goes, and text-anchor is swapped so
    the text keeps its place. SVGs without such text are returned unchanged.
    """
    import textshape as ts
    if not ts.has_rtl(svg):
        return svg

    def fix_open(m):
        tag, attrs, closed = m.group(1), m.group(2), m.group(3)
        if not re.search(r'\bdirection\s*=\s*["\']rtl["\']', attrs):
            return m.group(0)
        attrs = re.sub(r'\s+(direction|unicode-bidi)\s*=\s*(["\']).*?\2', "", attrs)
        anchor = re.search(r'\btext-anchor\s*=\s*(["\'])(.*?)\1', attrs)
        flip = {"start": "end", "end": "start"}
        if anchor:
            value = anchor.group(2).strip()
            attrs = attrs[:anchor.start()] + f'text-anchor="{flip.get(value, value)}"' + attrs[anchor.end():]
        elif tag == "text":
            attrs += ' text-anchor="end"'   # rtl start = the right edge
        return f"<{tag}{attrs}{closed}>"

    def fix_run(text: str) -> str:
        plain = html.unescape(text)
        if not ts.has_rtl(plain):
            return text
        lead = plain[:len(plain) - len(plain.lstrip())]
        trail = plain[len(plain.rstrip()):]
        return lead + _LRO + html.escape(ts.visual_forced(plain.strip()), quote=False) + _PDF + trail

    out, pos, depth = [], 0, 0
    for m in re.finditer(r"<[^>]+>", svg):
        chunk = svg[pos:m.start()]
        out.append(fix_run(chunk) if depth > 0 and chunk else chunk)
        tag = m.group(0)
        if _SVG_TEXT_OPEN.fullmatch(tag):
            out.append(_SVG_TEXT_OPEN.sub(fix_open, tag))
            if not tag.endswith("/>"):
                depth += 1
        elif re.fullmatch(r"</(text|tspan|textPath)\s*>", tag):
            depth = max(0, depth - 1)
            out.append(tag)
        else:
            out.append(tag)
        pos = m.end()
    out.append(svg[pos:])
    return "".join(out)


class Interior:
    def __init__(self, book: dict, base: Path, src: Path, spec: Spec, work: Path):
        self.book, self.base, self.src, self.spec, self.work = book, base, src, spec, work
        self.lab = be.labels(spec.lang)
        self.lab.update(book.get("labels") or {})
        self.plab = PRINT_LABELS.get(be.lang_base(spec.lang), PRINT_LABELS["en"])
        self.images: list[tuple[Path, str]] = []
        self.sections: list[str] = []
        self.toc: list[tuple[str, str, str]] = []   # (css class, href, title)
        (work / "text").mkdir(parents=True, exist_ok=True)
        (work / "images").mkdir(exist_ok=True)
        self.convert()

    # ---------------- content
    def convert(self):
        book, base = self.book, self.base
        for k, sec in enumerate(book["sections"], 1):
            sid = f"s{k:03d}"
            md_text = sec.get("markdown")
            sec_base = base
            if md_text is None:
                fpath = (base / sec["file"]).resolve()
                if not fpath.exists():
                    print(f"  ! missing section file: {sec['file']}", file=sys.stderr)
                    continue
                sec_base = fpath.parent
                raw = fpath.read_text(encoding="utf-8")
                if fpath.suffix.lower() in (".xhtml", ".html", ".htm"):
                    m = re.search(r"<body[^>]*>(.*)</body>", raw, re.S | re.I)
                    body_html = m.group(1) if m else raw
                    heads = [(int(h[0]), h[1], be.strip_tags(h[2])) for h in
                             re.findall(r"<h([1-3])[^>]*id=\"([^\"]+)\"[^>]*>(.*?)</h\1>", body_html, re.S)]
                    title = sec.get("title") or (heads[0][2] if heads else str(k))
                    self.add_section(sid, sec.get("type") or "chapter", body_html, title, heads, not sec.get("notoc"))
                    continue
                md_text = raw
            htitle, attrs = be.first_heading(md_text)
            stype = sec.get("type") or attrs.get("type") or "chapter"
            if stype not in be.SECTION_TYPES:
                stype = "chapter"
            conv = be.MD(sid, self.images, sec_base, base)
            conv.notes_label = self.lab["notes"]
            body_html = print_notes(conv.convert(md_text), conv)
            title = sec.get("title") or htitle or str(k)
            self.add_section(sid, stype, body_html, title, conv.heads, not (sec.get("notoc") or attrs.get("notoc")))
        for path, href in self.images:
            dest = self.work / "images" / href.split("/")[-1]
            if not path.exists():
                print(f"  ! image not found: {path}", file=sys.stderr)
            elif path.suffix.lower() == ".svg":
                dest.write_text(print_svg(path.read_text(encoding="utf-8")), encoding="utf-8")
            else:
                shutil.copy(path, dest)

    def add_section(self, sid, stype, body_html, title, heads, in_toc):
        cls = f"sec sec-{stype.replace(':', '-')}"
        self.sections.append(f'<section class="{cls}" id="{sid}">\n{body_html}\n</section>')
        if in_toc:
            self.toc.append(("toc-part" if stype == "part" else "toc-l1", f"#{sid}", be.strip_tags(title)))
            if self.spec.toc_depth >= 2:
                for lvl, hid, text in heads:
                    if lvl == 2:
                        self.toc.append(("toc-l2", f"#{hid}", be.strip_tags(text)))

    # ---------------- front matter (same content as the EPUB, laid out for paper)
    def front_matter(self) -> list[str]:
        book, lab, esc = self.book, self.lab, be.esc
        title, author = self.spec.title, book.get("author") or ""
        series = book.get("series") or {}
        if isinstance(series, str):
            series = {"name": series}
        out = []
        tp = ['<section class="front titlepage">']
        if series.get("name"):
            tp.append(f'<p class="tp-series">{esc(series["name"])}'
                      + (f' · {esc(lab["part"])} {esc(series["number"])}' if series.get("number") else "") + "</p>")
        tp.append(f'<h1 class="tp-title">{esc(title)}</h1>')
        if book.get("subtitle"):
            tp.append(f'<p class="tp-subtitle">{esc(book["subtitle"])}</p>')
        tp.append('<div class="tp-ornament">❖</div>')
        if author:
            tp.append(f'<p class="tp-author">{esc(author)}</p>')
        if book.get("publisher"):
            tp.append(f'<p class="tp-publisher">{esc(book["publisher"])}</p>')
        tp.append("</section>")
        out.append("\n".join(tp))
        year = (str(book.get("date") or "") or __import__("datetime").date.today().isoformat())[:4]
        cr = ['<section class="front copyright">', f"<p><strong>{esc(title)}</strong></p>"]
        if author:
            cr.append(f"<p>© {esc(year)} {esc(author)}</p>")
        cr.append(f"<p>{esc(book.get('rights') or lab['rights'])}</p>")
        if book.get("isbn_print"):
            cr.append(f"<p>ISBN: {esc(book['isbn_print'])}</p>")
        if book.get("publisher"):
            cr.append(f"<p>{esc(book['publisher'])}</p>")
        cr.append(f"<p>{esc(book.get('edition') or lab['edition'])} · {esc(year)}</p>")
        if book.get("copyright_note"):
            cr.append(f"<p>{esc(book['copyright_note'])}</p>")
        cr.append("</section>")
        out.append("\n".join(cr))
        if book.get("dedication"):
            out.append(f'<section class="front dedication"><p>{esc(book["dedication"])}</p></section>')
        if self.spec.toc and sum(1 for c, _, _ in self.toc if c != "toc-l2") >= 2:
            entries = self.toc
            if len(entries) > 40 and not self.book.get("print_toc_depth"):  # keep the contents to a page or two
                entries = [e for e in entries if e[0] != "toc-l2"]
            items = "\n".join(f'<li class="{c}"><a href="{h}">{esc(t)}</a></li>' for c, h, t in entries)
            out.append(f'<section class="front toc-print"><h1 class="toc-title">{esc(lab["toc"])}</h1>\n<ol>\n{items}\n</ol></section>')
        return out

    # ---------------- whole document for one layout pass
    @property
    def note_line(self) -> float:
        """Spacing of the ruled lines on notes pages (inches)."""
        return round(max(0.3, self.spec.font_pt * self.spec.line_height / 72 * 1.3), 3)

    def page_css(self, inside: float) -> str:
        s = self.spec
        b = BLEED if s.bleed else 0
        top, bottom, out = s.top + b, s.bottom + b, s.outside + b
        verso, recto = ("right", "left") if s.rtl else ("left", "right")
        cs = "" if s.digits == "decimal" else f", {s.digits}"
        heads_v = "string(booktitle, first-except)" if s.running_heads else "none"
        heads_r = "string(chapter, first-except)" if s.running_heads else "none"
        hdr_pt = round(s.font_pt * (0.72 if s.arabic_script else 0.78), 1)
        text_h = s.text_h
        line = self.note_line
        lines_h = round(text_h - 0.9, 2)
        latin_caps = "" if s.arabic_script else "font-variant: small-caps; letter-spacing: 0.06em;"
        return f"""
{font_faces_css()}
@page {{
  size: {s.page_w}in {s.page_h}in;
  margin: {top}in {out}in {bottom}in {out}in;
  @top-center {{ font-family: {s.head_stack}; font-size: {hdr_pt}pt; color: #555; vertical-align: bottom; padding-bottom: 0.2in; {latin_caps} }}
  @bottom-center {{ font-family: {s.body_stack}; font-size: {round(s.font_pt * 0.85, 1)}pt; color: #333; vertical-align: top; padding-top: 0.22in; }}
  @footnote {{ border-top: 0.5pt solid #999; padding-top: 4pt; margin-top: 10pt; }}
}}
@page :left {{ margin-left: {out}in; margin-right: {inside}in; }}
@page :right {{ margin-left: {inside}in; margin-right: {out}in; }}
@page front {{ counter-reset: page 0; @top-center {{ content: none; }} @bottom-center {{ content: none; }} }}
@page main:{verso} {{ @top-center {{ content: {heads_v}; }} @bottom-center {{ content: counter(page{cs}); }} }}
@page main:{recto} {{ @top-center {{ content: {heads_r}; }} @bottom-center {{ content: counter(page{cs}); }} }}
@page main:blank {{ @top-center {{ content: none; }} @bottom-center {{ content: none; }} }}
@page endblank {{ @top-center {{ content: none; }} @bottom-center {{ content: none; }} }}
body.print {{ font-family: {s.body_stack}; font-size: {s.font_pt}pt; line-height: {s.line_height}; }}
html[dir="rtl"] body.print {{ line-height: {s.line_height}; }}
h1, h2, h3, h4, h5, h6, .tp-series, .box-title, figcaption, th {{ font-family: {s.head_stack}; }}
.sec > h1:first-of-type {{ string-set: chapter content(), booktitle {css_str(s.title)}; }}
.sec {{ break-before: {"recto" if s.recto_chapters else "page"}; }}
body.print figure img, body.print .figure img {{ max-height: {round(text_h * (0.58 if s.theme == "kids" else 0.82), 2)}in; }}
{".sec > h1:first-of-type { margin-top: 0.2in; margin-bottom: 0.25in; }" if s.theme == "kids" else ""}
.copyright {{ padding-top: {round(max(0.5, text_h - 2.6), 2)}in; }}
.toc-print a::after {{ content: leader(dotted) " " target-counter(attr(href url), page{cs}); }}
::footnote-call {{ content: counter(footnote{cs}); }}
::footnote-marker {{ content: counter(footnote{cs}) ". "; }}
.extra-lines .ln {{ height: {line:.3f}in; }}
.extra-frame {{ height: {lines_h}in; }}
"""

    def document(self, inside: float, front_blank=False, pad=0, end_blank=False, front_only=False) -> str:
        s, book = self.spec, self.book
        parts = self.front_matter()
        if front_blank:
            parts.append('<div class="front front-blank"></div>')
        if not front_only:
            parts += self.sections
            for _ in range(pad):
                if s.theme == "kids":
                    parts.append(f'<section class="extra-page"><h2>{be.esc(self.plab["draw"])}</h2><div class="extra-frame"></div></section>')
                else:
                    rows = '<div class="ln"></div>' * int((s.text_h - 0.9) / self.note_line)
                    parts.append(f'<section class="extra-page"><h2>{be.esc(self.plab["notes"])}</h2><div class="extra-lines">{rows}</div></section>')
            if end_blank:
                parts.append('<div class="end-blank"></div>')
        css_dir = (SKILL / "assets" / "styles")
        return f"""<!DOCTYPE html>
<html lang="{be.esc(s.lang)}" dir="{s.direction}">
<head>
<meta charset="UTF-8"/>
<title>{be.esc(s.title)}</title>
<meta name="author" content="{be.esc(book.get('author') or '')}"/>
<link rel="stylesheet" href="{(css_dir / 'book.css').as_uri()}"/>
<link rel="stylesheet" href="{(css_dir / 'print.css').as_uri()}"/>
<style>{self.page_css(inside)}
{book.get('extra_css') or ''}
{book.get('print_css') or ''}</style>
</head>
<body class="theme-{be.esc(s.theme)} print">
{chr(10).join(parts)}
</body>
</html>
"""

    def image_warnings(self, inside: float) -> list[str]:
        out = []
        text_w = self.spec.trim_w - self.spec.outside - inside
        for path, href in self.images:
            if not path.exists() or path.suffix.lower() == ".svg":
                continue
            size = be.image_size(path)
            if not size:
                continue
            px = size[0]
            shown = min(px / 96, text_w)
            dpi = px / shown
            if dpi < 200:
                out.append(f"{path.name}: {px} px wide prints at about {dpi:.0f} dpi; "
                           f"use at least {math.ceil(text_w * 300)} px (300 dpi) or an SVG")
        return out


# ------------------------------------------------------------------ rendering

class Renderer:
    """WeasyPrint as a module, else the weasyprint command (e.g. weasyprint.exe on Windows)."""

    def __init__(self):
        try:
            import weasyprint  # noqa: F401  (only checks that it is installed)
            logging.getLogger("weasyprint").setLevel(logging.ERROR)
            logging.getLogger("fontTools").setLevel(logging.ERROR)
            self.mode = "module"
        except Exception:
            self.mode = "cli" if shutil.which("weasyprint") else None
        self.doc = None

    def render(self, html_path: Path, pdf_path: Path) -> tuple[int, int | None]:
        """Lay out and write the PDF. Returns (pages, front-matter pages or None if unknown)."""
        if self.mode == "module":
            from weasyprint import HTML
            doc = HTML(filename=str(html_path)).render()
            front = sum(1 for p in doc.pages if p._page_box.page_type.name == "front")
            doc.write_pdf(str(pdf_path))
            return len(doc.pages), front
        subprocess.run(["weasyprint", "-q", str(html_path), str(pdf_path)], check=True)
        return pdf_page_count(pdf_path), None


def pdf_page_count(path: Path) -> int:
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(path)).pages)
    except ImportError:
        data = path.read_bytes()
        m = re.findall(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", data)
        return max(int(x) for x in m) if m else len(re.findall(rb"/Type\s*/Page\b", data))


def build_interior(book, base, src, spec: Spec, out_pdf: Path, keep_html: Path | None = None) -> dict:
    work = Path(tempfile.mkdtemp(prefix="print_"))
    interior = Interior(book, base, src, spec, work)
    html_path = work / "text" / "book.html"
    renderer = Renderer()
    if renderer.mode is None:
        target = keep_html or out_pdf.with_suffix(".html")
        shutil.copytree(work, target.parent / "print-html", dirs_exist_ok=True)
        page = target.parent / "print-html" / "text" / "book.html"
        page.write_text(interior.document(spec.inside_for(150)), encoding="utf-8")
        shutil.rmtree(work, ignore_errors=True)
        return {"pdf": None, "html": page}
    state = dict(inside=spec.inside_for(150), front_blank=False, pad=0, end_blank=False)
    pages = front = 0
    for attempt in range(6):
        html_path.write_text(interior.document(**state), encoding="utf-8")
        pages, front = renderer.render(html_path, out_pdf)
        if front is None:  # command-line WeasyPrint: lay out the front matter alone to count it
            fp = work / "text" / "front.html"
            fp.write_text(interior.document(front_only=True, **state), encoding="utf-8")
            front = renderer.render(fp, work / "front.pdf")[0]
        core = pages - state["pad"] - int(state["end_blank"])
        front_raw = front - int(state["front_blank"])
        new = dict(state)
        new["front_blank"] = spec.recto_chapters and front_raw % 2 == 1
        new["pad"] = max(0, MIN_PAGES - core)
        total = core + new["pad"]
        new["end_blank"] = total % 2 == 1
        total += int(new["end_blank"])
        new["inside"] = spec.inside_for(total)
        if new == state:
            break
        state = new
    spec.inside = state["inside"]
    if keep_html:
        shutil.copytree(work, keep_html, dirs_exist_ok=True)
    shutil.rmtree(work, ignore_errors=True)
    return {"pdf": out_pdf, "pages": pages, "content_pages": pages - state["pad"] - int(state["end_blank"]),
            "added_pages": state["pad"], "end_blank": state["end_blank"], "front_pages": front,
            "inside": state["inside"], "image_warnings": interior.image_warnings(state["inside"]),
            "has_images": bool(interior.images)}


# ------------------------------------------------------------------ cover

def cover_args(book: dict, base: Path):
    import make_cover
    series = book.get("series") or {}
    if isinstance(series, str):
        series = {"name": series}
    args = ["--title", book.get("title", ""), "--out", "unused.jpg"]
    for flag, key in (("--subtitle", "subtitle"), ("--author", "author"), ("--niche", "niche"), ("--lang", "language"),
                      ("--age", "age"), ("--publisher", "publisher"), ("--layout", "cover_layout"),
                      ("--palette", "cover_palette")):
        if book.get(key):
            args += [flag, str(book[key])]
    if series.get("name"):
        args += ["--series", str(series["name"])]
        if series.get("number"):
            args += ["--number", str(series["number"])]
    if book.get("cover_art"):
        args += ["--art", str((base / book["cover_art"]).resolve())]
    return make_cover.parser().parse_args(args)


def wrap_lines(draw, text, font, max_w):
    import textshape as ts
    lines = []
    for para in re.split(r"\n\s*\n|\n", text.strip()):
        if para.strip():
            lines += ts.wrap_words(draw, para.strip(), font, max_w)
        lines.append("")
    return lines[:-1]


def build_cover(book, base, spec: Spec, pages: int, out_pdf: Path, guides_png: Path, dpi=300) -> dict:
    from PIL import Image, ImageDraw, ImageFilter
    import make_cover as mc
    import textshape as ts

    a = cover_args(book, base)
    variant = int(book.get("cover_variant") or 1)
    tw, th = spec.trim_w, spec.trim_h
    spine = round(pages * PAPER[spec.paper], 4)
    full_w, full_h = 2 * BLEED + 2 * tw + spine, th + 2 * BLEED
    px = lambda inch: round(inch * dpi)  # noqa: E731
    W, H = px(full_w), px(full_h)

    # front: the cover design drawn at print size, centred on the trim (bleed on all sides, then
    # the strip on the spine side is cut off)
    custom_front = book.get("print_cover_front")
    if custom_front:
        from PIL import ImageOps
        front = ImageOps.fit(Image.open((base / custom_front).resolve()).convert("RGB"), (px(tw + 2 * BLEED), px(th + 2 * BLEED)), Image.LANCZOS)
        niche, pal = mc.resolve_niche(a.niche), mc.choose(a, variant - 1)[1]
    else:
        front, niche, pal = mc.render_panel(a, tw + 2 * BLEED, th + 2 * BLEED, dpi, variant, bleed_in=BLEED)
    p = mc.P[pal]
    front = front.convert("RGB")
    fw = px(tw + BLEED)
    front = front.crop((0, 0, fw, front.height)) if spec.rtl else front.crop((front.width - fw, 0, front.width, front.height))

    # back + spine: the same artwork without type, blurred and toned down so text reads on it
    back_w_in = tw + 2 * BLEED + spine
    low = 60  # the background is blurred anyway: draw it small, blur, then enlarge
    bg, _, _ = mc.render_panel(a, back_w_in, full_h, low, variant, textless=True)
    bg = bg.convert("RGB").filter(ImageFilter.GaussianBlur(0.35 * low))
    bg = bg.resize((px(back_w_in), H), Image.BICUBIC)
    if not spec.rtl:
        bg = bg.transpose(Image.FLIP_LEFT_RIGHT)
    light = mc.luminance(p["bg1"]) > 0.55
    tone = Image.new("RGB", bg.size, mc.rgb(p["bg1"]))
    bg = Image.blend(bg, tone, 0.62 if light else 0.58)
    canvas = Image.new("RGB", (W, H), mc.rgb(p["bg1"]))
    if spec.rtl:  # [front | spine | back]
        canvas.paste(bg, (W - bg.width, 0))
        canvas.paste(front, (0, 0))
        spine_x0 = BLEED + tw
        back_x0 = BLEED + tw + spine
    else:         # [back | spine | front]
        canvas.paste(bg, (0, 0))
        canvas.paste(front, (W - fw, 0))
        back_x0, spine_x0 = BLEED, BLEED + tw
    d = ImageDraw.Draw(canvas)
    # text colours that read on the toned background (palette colours first)
    from PIL import ImageStat
    back_bg = tuple(int(v) for v in ImageStat.Stat(bg).mean[:3])
    dark_bg = rel_lum(back_bg) < 0.4
    plain = (250, 248, 242) if dark_bg else (28, 32, 38)
    ink = pick_color([mc.rgb(p["ink"])], back_bg, 4.5, plain)
    accent = pick_color([mc.rgb(p["accent"]), mc.rgb(p["ink"])], back_bg, 3.0, plain)
    sub = pick_color([mc.rgb(p.get("sub", p["ink"]))], back_bg, 4.0, ink)
    title_font = N_font(mc, niche, a.title, "title")
    small_font = N_font(mc, niche, a.title, "small")
    body_font = "amiri" if spec.arabic_script else "crimson"
    pt = lambda v: max(8, round(v * dpi / 72))  # noqa: E731

    # ---- back cover
    m_out, m_spine, m_top = 0.55, 0.5, 0.65
    if spec.rtl:
        x_left, x_right = back_x0 + m_spine, back_x0 + tw - m_out
    else:
        x_left, x_right = back_x0 + m_out, back_x0 + tw - m_spine
    box_w = px(x_right - x_left)
    anchor_x = px(x_right) if spec.rtl else px(x_left)
    anchor = "ra" if spec.rtl else "la"
    y = px(BLEED + m_top)
    bc_w, bc_h = BARCODE
    bc_y0 = BLEED + th - 0.3 - bc_h
    text_bottom = px(bc_y0 - 0.35)
    headline = book.get("tagline") or a.title
    hf, hlines, hlh = ts.fit_text(d, headline, title_font, box_w, px(1.3), 3, pt(22), minimum=pt(13), line_gap=1.12)
    for i, ln in enumerate(hlines):
        ts.draw_text(d, (anchor_x, y + i * hlh), ln, hf, accent, anchor=anchor)
    y += ts.block_height(hf, len(hlines), hlh) + px(0.22)
    d.line([(anchor_x, y), (anchor_x + (-1 if spec.rtl else 1) * px(0.9), y)], fill=accent, width=max(2, px(0.012)))
    y += px(0.25)
    blurb = (book.get("back_cover") or book.get("description") or "").replace("\\n", "\n").strip()
    bio = (book.get("author_bio") or "").replace("\\n", "\n").strip()
    bio_reserve = 0
    if bio:
        bio_font = ts.load_font(body_font, pt(11 if spec.arabic_script else 9.5))
        bio_lines = wrap_lines(d, bio, bio_font, box_w)
        bio_lh = ts.line_height(bio_font, bio, 1.3)
        bio_reserve = len(bio_lines) * bio_lh + px(0.35)
    if blurb:
        size = pt(14.5 if spec.arabic_script else 12.5)
        while True:
            bf = ts.load_font(body_font, size)
            lines = wrap_lines(d, blurb, bf, box_w)
            lh = ts.line_height(bf, blurb, 1.38)
            need = sum(lh if ln else int(lh * 0.55) for ln in lines)
            if y + need <= text_bottom - bio_reserve or size <= pt(8.5):
                break
            size = int(size * 0.95)
        if y + need > text_bottom - bio_reserve:
            print("  ! back cover text is too long for the back cover; shorten back_cover", file=sys.stderr)
        for ln in lines:
            if ln:
                ts.draw_text(d, (anchor_x, y), ln, bf, ink, anchor=anchor)
                y += lh
            else:
                y += int(lh * 0.55)
    else:
        print("  ! no back_cover (or description) text: the back cover only has the title", file=sys.stderr)
    if bio:
        y += px(0.3)
        d.line([(anchor_x, y), (anchor_x + (-1 if spec.rtl else 1) * px(0.4), y)], fill=sub, width=max(2, px(0.008)))
        y += px(0.15)
        for ln in bio_lines:
            if ln:
                ts.draw_text(d, (anchor_x, y), ln, bio_font, sub, anchor=anchor)
            y += bio_lh
    # barcode: KDP's help pages disagree on the corner (lower left vs lower right), so both lower
    # corners of the back cover stay free of text; KDP prints its barcode on a white box itself
    zones = []
    for x0 in (back_x0 + 0.3, back_x0 + tw - 0.3 - bc_w):
        zones.append((px(x0), px(bc_y0), px(x0 + bc_w), px(bc_y0 + bc_h)))
    own = book.get("barcode_image")
    if own:  # the user's own barcode (then choose "my cover includes a barcode" on KDP)
        side = str(book.get("barcode_side") or "outer")
        outer_is_left = not spec.rtl
        box = zones[0] if (side == "outer") == outer_is_left else zones[1]
        code = Image.open((base / own).resolve()).convert("RGB")
        code.thumbnail((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)
        d.rectangle(box, fill=(255, 255, 255))
        canvas.paste(code, (box[0] + (box[2] - box[0] - code.width) // 2, box[1] + (box[3] - box[1] - code.height) // 2))
    pub = book.get("publisher") or ""
    if pub:
        pf = ts.load_font(small_font, pt(9))
        px_pub = px(back_x0 + tw - m_out) if spec.rtl else px(back_x0 + m_out)
        ts.draw_text(d, (px_pub, px(bc_y0 - 0.1)), pub, pf, sub, anchor=("rd" if spec.rtl else "ld"))

    # ---- spine: title and author, top of the letters toward the front cover
    spine_text = pages >= SPINE_TEXT_MIN_PAGES and spine >= 0.18
    if spine_text:
        sp_h = px(spine - 2 * 0.0625)   # KDP: 0.0625 in clear on each side of spine text
        length = px(th - 2 * 0.45)
        strip = Image.new("RGBA", (length, px(spine)), (0, 0, 0, 0))
        sd = ImageDraw.Draw(strip)
        cap = min(sp_h * 0.72, pt(26))
        author = a.author or ""
        af = ts.load_font(small_font, max(8, int(min(cap * 0.75, pt(15)))))
        aw = ts.text_width(sd, author, af) if author else 0
        title_room = length - aw - (px(0.4) if author else 0)
        size = int(cap)
        while size > 8:
            tf = ts.load_font(title_font, size)
            if ts.text_width(sd, a.title, tf) <= title_room:
                break
            size = int(size * 0.94)
        mid = strip.height // 2
        t_anchor, a_anchor = ("rm", "lm") if spec.rtl else ("lm", "rm")
        t_x, a_x = (length, 0) if spec.rtl else (0, length)
        ts.draw_text(sd, (t_x, mid), a.title, tf, ink + (255,), anchor=t_anchor)
        if author:
            ts.draw_text(sd, (a_x, mid), author, af, accent + (255,), anchor=a_anchor)
        rot = strip.rotate(90 if spec.rtl else -90, expand=True)
        canvas.paste(rot, (px(spine_x0 + spine / 2) - rot.width // 2, px(full_h / 2) - rot.height // 2), rot)

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_pdf, "PDF", dpi=(W / full_w, H / full_h), quality=95)

    # ---- guides preview (not for upload)
    g = canvas.copy()
    gd = ImageDraw.Draw(g, "RGBA")
    lw = max(3, px(0.01))
    gd.rectangle((px(BLEED), px(BLEED), px(full_w - BLEED), px(full_h - BLEED)), outline=(255, 0, 0, 255), width=lw)
    for x in (spine_x0, spine_x0 + spine):
        gd.line([(px(x), 0), (px(x), H)], fill=(0, 120, 255, 255), width=lw)
    for x0, x1 in ((BLEED, BLEED + tw), (BLEED + tw + spine, full_w - BLEED)):
        gd.rectangle((px(x0 + 0.25), px(BLEED + 0.25), px(x1 - 0.25), px(full_h - BLEED - 0.25)), outline=(0, 170, 0, 255), width=lw)
    for z in zones:
        gd.rectangle(z, outline=(230, 170, 0, 255), width=lw)
    scale = 2000 / W
    g = g.resize((2000, round(H * scale)), Image.LANCZOS)
    g.save(guides_png)
    return {"pdf": out_pdf, "guides": guides_png, "spine": spine, "width": full_w, "height": full_h,
            "spine_text": spine_text, "niche": niche, "palette": pal}


def rel_lum(c) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(c1, c2) -> float:
    a, b = sorted((rel_lum(c1), rel_lum(c2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def pick_color(candidates, bg, minimum, fallback):
    for c in candidates:
        if contrast(c, bg) >= minimum:
            return c
    return fallback


def N_font(mc, niche, text, role):
    pair = mc.N[niche][3] if role == "title" else mc.N[niche][4]
    import textshape as ts
    return ts.resolve_font_name(pair[0] if ts.has_arabic(text) else pair[1], text)


# ------------------------------------------------------------------ checks and report

def check_pdfs(interior: Path | None, cover: Path | None, spec: Spec, cover_info: dict | None) -> list[str]:
    notes = []
    try:
        from pypdf import PdfReader
    except ImportError:
        return ["(pip install pypdf to check page sizes and embedded fonts)"]
    if interior and interior.exists():
        r = PdfReader(str(interior))
        sizes = {(round(float(pg.mediabox.width) / 72, 3), round(float(pg.mediabox.height) / 72, 3)) for pg in r.pages}
        want = (round(spec.page_w, 3), round(spec.page_h, 3))
        if sizes != {want}:
            notes.append(f"interior page sizes {sizes} differ from {want}")
        missing = set()
        for pg in r.pages:
            fonts = (pg.get("/Resources") or {}).get("/Font") or {}
            for f in fonts.values():
                f = f.get_object()
                desc = f.get("/FontDescriptor")
                if desc is None and "/DescendantFonts" in f:
                    desc = f["/DescendantFonts"][0].get_object().get("/FontDescriptor")
                if desc is None:
                    if f.get("/Subtype") != "/Type3":
                        missing.add(str(f.get("/BaseFont")))
                    continue
                desc = desc.get_object()
                if not any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3")):
                    missing.add(str(f.get("/BaseFont")))
        if missing:
            notes.append("fonts not embedded: " + ", ".join(sorted(missing)))
        n = len(r.pages)
        if n < MIN_PAGES or n % 2:
            notes.append(f"interior has {n} pages (needs an even number, at least {MIN_PAGES})")
    if cover and cover.exists() and cover_info:
        r = PdfReader(str(cover))
        pg = r.pages[0]
        w, h = float(pg.mediabox.width) / 72, float(pg.mediabox.height) / 72
        if abs(w - cover_info["width"]) > 0.01 or abs(h - cover_info["height"]) > 0.01:
            notes.append(f"cover is {w:.3f} x {h:.3f} in, expected {cover_info['width']:.3f} x {cover_info['height']:.3f}")
    return notes


def write_specs(path: Path, spec: Spec, book: dict, interior: dict | None, cover: dict | None, pages: int, warnings: list[str]):
    rows = [("Trim size", trim_label(spec.trim_w, spec.trim_h) + ("" if is_kdp_trim(spec.trim_w, spec.trim_h) else "  (not a KDP size)")),
            ("Ink and paper", PAPER_NAMES[spec.paper]),
            ("Bleed", "yes (page " + f"{spec.page_w:g} x {spec.page_h:g} in)" if spec.bleed else "no bleed"),
            ("Reading direction", "right to left (bound on the right)" if spec.rtl else "left to right"),
            ("Page count", str(pages))]
    if interior and interior.get("pdf"):
        rows += [("Content pages", f"{interior['content_pages']} (+{interior['added_pages']} notes pages, "
                  f"+{int(interior['end_blank'])} blank page at the end)"),
                 ("Inside margin (gutter)", f"{interior['inside']:g} in (KDP minimum for {pages} pages: {kdp_inside_margin(pages):g} in)"),
                 ("Outside / top / bottom", f"{spec.outside:g} / {spec.top:g} / {spec.bottom:g} in"),
                 ("Body type", f"{spec.font_pt:g} pt")]
    if cover:
        rows += [("Spine width", f"{cover['spine']:.4f} in ({cover['spine'] * 25.4:.2f} mm)"),
                 ("Cover size with bleed", f"{cover['width']:.4f} x {cover['height']:.4f} in"),
                 ("Spine text", "yes" if cover["spine_text"] else f"no (needs {SPINE_TEXT_MIN_PAGES}+ pages)"),
                 ("Barcode area", f"both lower corners of the back cover kept clear ({BARCODE[0]:g} x {BARCODE[1]:g} in each); "
                  "KDP adds its barcode in one of them" + (" (your own barcode is on the cover: tell KDP so)" if book.get("barcode_image") else ""))]
    lines = [f"# Print specs: {spec.title}", "", "| Item | Value |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in rows]
    lines += ["", "## Upload to Amazon KDP (paperback)", "",
              "1. Paperback Content > Print ISBN: a free KDP ISBN or your own (not the ebook's).",
              f"2. Print options: **{PAPER_NAMES[spec.paper]}**, trim **{spec.trim_w:g} x {spec.trim_h:g} in**, "
              f"**{'Bleed (PDF only)' if spec.bleed else 'No bleed'}**, cover finish matte or glossy.",
              "3. Manuscript: upload the interior PDF.",
              "4. Book cover: choose \"Upload a cover you already have (print-ready PDF only)\" and upload the cover PDF.",
              "5. Launch Previewer and look at every page before you approve. Order a proof copy for a first book.",
              "",
              "If you change the text, fonts or trim size, the page count changes: rebuild the interior and the cover together",
              "(the spine width depends on the page count)."]
    if spec.rtl:
        lines += ["", "## Right-to-left book", "",
                  "Page 1 is a left-hand page and the binding is on the right; the front cover is left of the spine."]
        if be.lang_base(spec.lang) in KDP_RTL_PRINT:
            lines += ["On KDP set the reading direction to right to left; the interior must be a PDF, and standard color",
                      "may not be offered for this language (check the KDP language pages)."]
        else:
            lines += ["KDP does not take paperbacks in this language at present (ebook only: see KDP's Arabic and",
                      "supported-languages help pages), so use a printer that offers right-to-left binding, such as",
                      "IngramSpark / Lightning Source or a local printer, tell them the book is bound on the right, and",
                      "rebuild with their trim size, paper and page count if their specifications differ."]
    if warnings:
        lines += ["", "## To check", ""] + [f"- {w}" for w in warnings]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ main

def list_sizes():
    print("KDP paperback trim sizes (inches):", ", ".join(KDP_TRIMS))
    print("Other names:", ", ".join(f"{k}={v}" for k, v in TRIM_ALIASES.items()))
    print("Paper (spine inches per page):", ", ".join(f"{k}={v}" for k, v in PAPER.items()))
    print("Inside margin by page count: 24-150: 0.375, 151-300: 0.5, 301-500: 0.625, 501-700: 0.75, 701-828: 0.875")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", nargs="?", help="book.md or a folder holding book.json")
    ap.add_argument("--trim", help="trim size, e.g. 6x9, 5.5x8.5, 8.5x8.5, a5, 15x23cm")
    ap.add_argument("--paper", help="white | cream | color | standard-color")
    ap.add_argument("--bleed", dest="bleed", action="store_true", default=None, help="pages with bleed (art to the edge)")
    ap.add_argument("--no-bleed", dest="bleed", action="store_false")
    ap.add_argument("--font-size", type=float, help="body type size in points")
    ap.add_argument("--inside", type=float, help="force a larger inside margin (inches)")
    ap.add_argument("--pages", type=int, help="page count for --cover-only (default: read the interior PDF)")
    ap.add_argument("--interior-only", action="store_true")
    ap.add_argument("--cover-only", action="store_true")
    ap.add_argument("--keep-html", action="store_true", help="also keep the print HTML (to inspect or restyle)")
    ap.add_argument("--out-dir", help="output folder (default: <book folder>/print)")
    ap.add_argument("--sizes", action="store_true", help="list trim sizes and paper types")
    a = ap.parse_args(argv)
    if a.sizes:
        list_sizes()
        return 0
    if not a.source:
        ap.error("give book.md or a book folder")
    src = Path(a.source).resolve()
    if not src.exists():
        sys.exit(f"Not found: {src}")
    book, base = be.load_book(src)
    spec = Spec(book, a)
    spec.inside = spec.inside_for(150)
    project = src if src.is_dir() else src.parent
    out_dir = Path(a.out_dir).resolve() if a.out_dir else project / "print"
    out_dir.mkdir(parents=True, exist_ok=True)
    series = book.get("series") or {}
    number = series.get("number") if isinstance(series, dict) else ""
    name = book.get("output") or (be.slugify(spec.title) + (f"-{number}" if number else ""))
    interior_pdf, cover_pdf = out_dir / f"{name}-interior.pdf", out_dir / f"{name}-cover.pdf"
    warnings: list[str] = []
    if not is_kdp_trim(spec.trim_w, spec.trim_h):
        warnings.append(f"{spec.trim_w:g} x {spec.trim_h:g} in is not a KDP trim size (fine for other printers)")
    if spec.rtl and be.lang_base(spec.lang) not in KDP_RTL_PRINT:
        warnings.append("KDP does not print paperbacks in this language at present: use a printer with right-to-left binding "
                        "(see 'Right-to-left book' above)")

    interior = None
    pages = a.pages
    if not a.cover_only:
        print(f"Interior: {trim_label(spec.trim_w, spec.trim_h)}, {spec.paper} paper, {'bleed' if spec.bleed else 'no bleed'}, "
              f"{spec.direction}, {spec.font_pt:g} pt ...")
        interior = build_interior(book, base, src, spec, interior_pdf, out_dir / "print-html" if a.keep_html else None)
        if interior.get("pdf") is None:
            print(f"  WeasyPrint is not installed, so the interior PDF was not made. Print HTML: {interior['html']}\n"
                  "  Install it (pip install weasyprint, or weasyprint.exe on Windows) and run this again, or run it in\n"
                  "  Google Colab (see platforms/gemini.md).", file=sys.stderr)
        else:
            pages = interior["pages"]
            print(f"  {interior_pdf}  ({pages} pages, inside margin {interior['inside']:g} in)")
            if interior["added_pages"]:
                warnings.append(f"the book had {interior['content_pages']} pages; {interior['added_pages']} notes pages were added "
                                f"to reach the {MIN_PAGES}-page minimum (better: add real content)")
            warnings += interior["image_warnings"]
            if interior["has_images"] and spec.paper in ("white", "cream"):
                warnings.append("the book has pictures: on a black & white interior they print in shades of gray")
    if pages is None and interior_pdf.exists():
        pages = pdf_page_count(interior_pdf)
    cover = None
    if not a.interior_only:
        if not pages:
            sys.exit("Page count unknown: build the interior first or pass --pages N")
        if pages > MAX_PAGES:
            warnings.append(f"{pages} pages is over KDP's {MAX_PAGES}-page maximum: split the book or use a larger trim")
        if spec.paper == "standard-color" and not 72 <= pages <= 600:
            warnings.append("KDP standard color needs 72-600 pages; use premium color (paper: color)")
        try:
            cover = build_cover(book, base, spec, pages, cover_pdf, out_dir / f"{name}-cover-guides.png")
            print(f"  {cover_pdf}  ({cover['width']:.3f} x {cover['height']:.3f} in, spine {cover['spine']:.3f} in)")
        except ImportError:
            warnings.append("Pillow is not installed (pip install pillow): no cover PDF")
    warnings += check_pdfs(interior_pdf if interior and interior.get("pdf") else None, cover_pdf if cover else None, spec, cover)
    write_specs(out_dir / "print-specs.md", spec, book, interior, cover, pages or 0, warnings)
    print(f"  {out_dir / 'print-specs.md'}")
    for w in warnings:
        print(f"  ! {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
