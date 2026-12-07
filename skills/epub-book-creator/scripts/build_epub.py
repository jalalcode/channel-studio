#!/usr/bin/env python3
"""Build a valid EPUB 3 book (with EPUB 2 fallbacks) from Markdown. Standard library only.

Two input forms:

  1. One Markdown file with a front-matter block (the simplest; good for chat agents):
         python build_epub.py book.md
     Every level-1 heading (# ...) starts a new chapter file.

  2. A project folder with book.json (for long books written chapter by chapter):
         python build_epub.py my-book/            # reads my-book/book.json
     See templates/book.example.json for every field.

Options:
  --out FILE.epub     output path (default: next to the input, named after the title)
  --no-cover          do not generate a cover when none is given
  --no-validate       skip the checks run after building

Markdown supported: headings (with {type=chapter|part|introduction|preface|conclusion|appendix|
glossary|bibliography|acknowledgments|dedication|epigraph|afterword|notoc} after an H1),
paragraphs, **bold**, *italic*, ~~strike~~, ==highlight==, `code`, links, images (a lone image line
becomes a figure; its "title" is the caption), lists (nested), > quotes, tables, fenced code,
--- rules, footnotes ([^1] and [^1]: text), boxes (:::tip Title ... :::), and page breaks
(\\pagebreak). Raw XHTML blocks (<svg>, <div>, <table>...) pass through unchanged.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import mimetypes
import re
import shutil
import sys
import tempfile
import uuid
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
CSS_FILE = SKILL / "assets" / "styles" / "book.css"

RTL_LANGS = {"ar", "he", "fa", "ur", "ps", "sd", "ug", "yi", "dv", "ckb"}

LABELS = {
    "ar": dict(toc="المحتويات", cover="الغلاف", title_page="صفحة العنوان", copyright="حقوق النشر", start="بداية الكتاب",
               rights="جميع الحقوق محفوظة.", notes="الهوامش", back="رجوع", series="سلسلة", part="الجزء", by="تأليف",
               landmarks="معالم الكتاب", published="نُشر", edition="الطبعة الأولى", generated="صُنع هذا الكتاب الإلكتروني بصيغة EPUB 3."),
    "en": dict(toc="Contents", cover="Cover", title_page="Title Page", copyright="Copyright", start="Start of content",
               rights="All rights reserved.", notes="Notes", back="Back", series="Series", part="Book", by="by",
               landmarks="Landmarks", published="Published", edition="First edition", generated="This ebook was produced in EPUB 3 format."),
    "fr": dict(toc="Table des matières", cover="Couverture", title_page="Page de titre", copyright="Droits d'auteur", start="Début du livre",
               rights="Tous droits réservés.", notes="Notes", back="Retour", series="Série", part="Tome", by="par",
               landmarks="Repères", published="Publié", edition="Première édition", generated="Ce livre numérique a été produit au format EPUB 3."),
    "es": dict(toc="Índice", cover="Portada", title_page="Portadilla", copyright="Derechos", start="Inicio",
               rights="Todos los derechos reservados.", notes="Notas", back="Volver", series="Serie", part="Libro", by="por",
               landmarks="Puntos de referencia", published="Publicado", edition="Primera edición", generated="Este libro electrónico se produjo en formato EPUB 3."),
    "de": dict(toc="Inhalt", cover="Umschlag", title_page="Titelseite", copyright="Impressum", start="Beginn",
               rights="Alle Rechte vorbehalten.", notes="Anmerkungen", back="Zurück", series="Reihe", part="Band", by="von",
               landmarks="Orientierungspunkte", published="Veröffentlicht", edition="Erste Auflage", generated="Dieses E-Book wurde im Format EPUB 3 erstellt."),
    "tr": dict(toc="İçindekiler", cover="Kapak", title_page="Başlık Sayfası", copyright="Telif", start="Başlangıç",
               rights="Tüm hakları saklıdır.", notes="Notlar", back="Geri", series="Seri", part="Kitap", by="",
               landmarks="İşaretler", published="Yayın", edition="Birinci baskı", generated="Bu e-kitap EPUB 3 biçiminde üretildi."),
    "id": dict(toc="Daftar Isi", cover="Sampul", title_page="Halaman Judul", copyright="Hak Cipta", start="Awal",
               rights="Hak cipta dilindungi.", notes="Catatan", back="Kembali", series="Seri", part="Buku", by="oleh",
               landmarks="Penanda", published="Terbit", edition="Edisi pertama", generated="E-book ini dibuat dalam format EPUB 3."),
}

SECTION_TYPES = {"chapter", "part", "introduction", "preface", "foreword", "prologue", "epilogue", "conclusion",
                 "appendix", "glossary", "bibliography", "acknowledgments", "dedication", "epigraph",
                 "afterword", "index", "colophon", "toc", "titlepage", "copyright-page", "frontmatter",
                 "backmatter", "bodymatter", "z3998:fiction", "abstract"}
FRONT_TYPES = {"dedication", "epigraph", "foreword", "preface", "acknowledgments", "introduction", "prologue", "abstract"}
BACK_TYPES = {"appendix", "glossary", "bibliography", "afterword", "index", "colophon", "epilogue", "conclusion"}

IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif",
               ".svg": "image/svg+xml", ".webp": "image/webp"}
FONT_TYPES = {".ttf": "font/ttf", ".otf": "font/otf", ".woff": "font/woff", ".woff2": "font/woff2"}


def lang_base(lang: str) -> str:
    return (lang or "en").lower().replace("_", "-").split("-")[0]


def labels(lang: str) -> dict:
    return LABELS.get(lang_base(lang), LABELS["en"])


def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


# ====================================================================== Markdown -> XHTML

class MD:
    """A small, strict Markdown converter that always emits well-formed XHTML."""

    BOX_TYPES = {"note", "tip", "warning", "important", "definition", "example", "exercise", "quiz", "answer",
                 "summary", "info", "quote", "story", "activity", "objectives", "keypoints", "hadith", "ayah",
                 "rule", "case", "question", "reflection", "fact"}

    def __init__(self, sec_id: str, images: list, base_dir: Path, project_dir: Path | None = None):
        self.sec_id = sec_id
        self.images = images          # collects (src_path, href_in_epub)
        self.base_dir = base_dir
        self.project_dir = project_dir or base_dir
        self.heads: list[tuple[int, str, str]] = []  # (level, id, text)
        self.notes: dict[str, str] = {}
        self.note_order: list[str] = []
        self.hcount = 0
        self.has_svg = False
        self.has_math = False

    # ---------------- inline
    def inline(self, text: str) -> str:
        codes: list[str] = []

        def keep_code(m):
            codes.append("<code>" + esc(m.group(1)) + "</code>")
            return f"\x00{len(codes) - 1}\x00"

        text = re.sub(r"`([^`]+)`", keep_code, text)
        raws: list[str] = []

        def keep_raw(m):
            raws.append(m.group(0))
            return f"\x01{len(raws) - 1}\x01"

        # allow a few safe inline tags written by the agent
        text = re.sub(r"</?(?:br|sup|sub|small|span|abbr|ruby|rt|rp|bdi|bdo|kbd|q|cite|dfn|time|u|s|em|strong|mark|i|b)(?:\s[^<>]*)?/?>", keep_raw, text)
        text = esc(text).replace("&quot;", '"').replace("&#x27;", "'")

        def protect(markup: str) -> str:
            raws.append(markup)
            return f"\x01{len(raws) - 1}\x01"

        def img(m):
            alt, src, title = html.unescape(m.group(1)), html.unescape(m.group(2)), html.unescape(m.group(3) or "")
            href = self.add_image(src)
            t = f' title="{esc(title)}"' if title else ""
            return protect(f'<img src="{esc(href)}" alt="{esc(alt)}"{t}/>')

        text = re.sub(r'!\[([^\]]*)\]\(\s*([^)\s]+)(?:\s+"([^"]*)")?\s*\)', img, text)

        def autolink(m):
            url = html.unescape(m.group(1))
            return protect(f'<a href="{esc(url)}" rel="external">{esc(url)}</a>')

        text = re.sub(r"&lt;(https?://[^\s<>]+?)&gt;", autolink, text)

        def link(m):
            label, href = m.group(1), html.unescape(m.group(2))
            ext = ' rel="external"' if re.match(r"https?:", href) else ""
            raws.append(f'<a href="{esc(href)}"{ext}>')
            open_i = len(raws) - 1
            raws.append("</a>")
            return f"\x01{open_i}\x01{label}\x01{open_i + 1}\x01"

        text = re.sub(r"\[([^\]]+)\]\(\s*([^)\s]+)\s*\)", link, text)

        def bare(m):
            url = m.group(0)
            tail = ""
            while url and url[-1] in ".,;:!?)]»":
                if url.endswith("&amp;"):
                    break
                tail = url[-1] + tail
                url = url[:-1]
            real = html.unescape(url)
            return protect(f'<a href="{esc(real)}" rel="external">{esc(real)}</a>') + tail

        text = re.sub(r"(?<![\w/\x01])https?://(?:(?!&lt;|&gt;|&quot;|&#x27;)[^\s<\x01])+", bare, text)

        def fnref(m):
            key = m.group(1)
            if key not in self.note_order:
                self.note_order.append(key)
            n = self.note_order.index(key) + 1
            return f'<a epub:type="noteref" role="doc-noteref" id="{self.sec_id}-fnref-{esc(key)}" href="#{self.sec_id}-fn-{esc(key)}"><sup>{n}</sup></a>'

        text = re.sub(r"\[\^([^\]\s]+)\]", fnref, text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<![\w*])__(.+?)__(?![\w*])", r"<strong>\1</strong>", text)
        text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
        text = re.sub(r"(?<![\w])_(?!\s)(.+?)(?<!\s)_(?![\w])", r"<em>\1</em>", text)
        text = re.sub(r"~~(.+?)~~", r"<del>\1</del>", text)
        text = re.sub(r"==(.+?)==", r"<mark>\1</mark>", text)
        for _ in range(3):
            text = re.sub(r"\x01(\d+)\x01", lambda m: self.fix_void(raws[int(m.group(1))]), text)
        text = re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)
        return text

    @staticmethod
    def fix_void(tag: str) -> str:
        if re.match(r"<br\b", tag) and not tag.endswith("/>"):
            return "<br/>"
        return tag

    def add_image(self, src: str) -> str:
        if re.match(r"(https?:)?//", src):
            print(f"  ! remote image not allowed in EPUB, download it first: {src}", file=sys.stderr)
            return src
        path = (self.base_dir / src).resolve()
        if not path.exists():  # also accept paths written relative to the project folder
            alt = (self.project_dir / src.lstrip("./")).resolve()
            if alt.exists():
                path = alt
        name = re.sub(r"[^\w.\-]+", "_", Path(src).name)
        href = f"../images/{name}"
        for p, h in self.images:
            if p == path:
                return h
        if any(h == href for _, h in self.images):
            href = f"../images/{len(self.images)}_{name}"
        self.images.append((path, href))
        return href

    # ---------------- blocks
    def heading_id(self) -> str:
        self.hcount += 1
        return f"{self.sec_id}-h{self.hcount}"

    def convert(self, text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\t", "    ")
        text = self.extract_notes(text)
        body = self.blocks(text.split("\n"))
        if self.note_order:
            items = []
            lab = self.notes_label
            for i, key in enumerate(self.note_order, 1):
                content = self.inline(self.notes.get(key, ""))
                items.append(f'<aside epub:type="footnote" role="doc-footnote" id="{self.sec_id}-fn-{esc(key)}">'
                             f'<p><a href="#{self.sec_id}-fnref-{esc(key)}" role="doc-backlink">{i}.</a> {content}</p></aside>')
            body += f'\n<section class="footnotes" epub:type="footnotes" role="doc-endnotes"><h2 class="notes-title">{esc(lab)}</h2>\n' + "\n".join(items) + "\n</section>"
        if "<svg" in body:
            self.has_svg = True
        if "<math" in body:
            self.has_math = True
        return body

    notes_label = "Notes"

    def extract_notes(self, text: str) -> str:
        out = []
        lines = text.split("\n")
        i = 0
        while i < len(lines):
            m = re.match(r"^\[\^([^\]\s]+)\]:\s*(.*)$", lines[i])
            if m:
                key, content = m.group(1), [m.group(2)]
                i += 1
                while i < len(lines) and lines[i].startswith("    "):
                    content.append(lines[i].strip())
                    i += 1
                self.notes[key] = " ".join(content)
                continue
            out.append(lines[i])
            i += 1
        return "\n".join(out)

    def blocks(self, lines: list[str]) -> str:
        out: list[str] = []
        i = 0
        n = len(lines)
        while i < n:
            line = lines[i]
            s = line.strip()
            if not s:
                i += 1
                continue
            # fenced code
            m = re.match(r"^(```|~~~)\s*([\w+-]*)", s)
            if m:
                fence, lang = m.group(1), m.group(2)
                i += 1
                buf = []
                while i < n and not lines[i].strip().startswith(fence):
                    buf.append(lines[i])
                    i += 1
                i += 1
                cls = f' class="language-{esc(lang)}"' if lang else ""
                out.append(f'<pre dir="ltr"><code{cls}>' + esc("\n".join(buf)) + "</code></pre>")
                continue
            # page break
            if s in ("\\pagebreak", "<!-- pagebreak -->", "\\newpage"):
                out.append('<div class="pagebreak"></div>')
                i += 1
                continue
            # boxes  :::type Title
            m = re.match(r"^:::\s*([\w-]+)\s*(.*)$", s)
            if m:
                kind, title = m.group(1).lower(), m.group(2).strip()
                depth, buf = 1, []
                i += 1
                while i < n:
                    t = lines[i].strip()
                    if re.match(r"^:::\s*[\w-]+", t):
                        depth += 1
                    elif t == ":::":
                        depth -= 1
                        if depth == 0:
                            break
                    buf.append(lines[i])
                    i += 1
                i += 1
                kind_cls = kind if kind in self.BOX_TYPES else "note"
                head = f'<p class="box-title">{self.inline(title)}</p>' if title else ""
                inner = self.blocks(buf)
                out.append(f'<aside class="box box-{kind_cls}">{head}\n{inner}\n</aside>' if kind_cls not in ("answer",) else
                           f'<div class="box box-answer">{head}\n{inner}\n</div>')
                continue
            # headings
            m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", s)
            if m:
                level, txt = len(m.group(1)), m.group(2)
                txt = re.sub(r"\s*\{[^}]*\}\s*$", "", txt)
                hid = self.heading_id()
                self.heads.append((level, hid, txt))
                out.append(f'<h{level} id="{hid}">{self.inline(txt)}</h{level}>')
                i += 1
                continue
            # horizontal rule
            if re.match(r"^(\*\s*){3,}$|^(-\s*){3,}$|^(_\s*){3,}$", s):
                out.append('<hr class="scene-break"/>')
                i += 1
                continue
            # raw xhtml block
            if re.match(r"^<(svg|div|figure|table|section|aside|p|blockquote|ul|ol|math|img|hr|dl|details|nav|center)\b", s):
                buf = []
                while i < n and lines[i].strip():
                    buf.append(lines[i])
                    i += 1
                block = "\n".join(buf)
                block = re.sub(r'(<img\b[^>]*?src=")([^"]+)(")', lambda mm: mm.group(1) + self.add_image(mm.group(2)) + mm.group(3), block)
                out.append(block)
                continue
            # blockquote
            if s.startswith(">"):
                buf = []
                while i < n and lines[i].strip().startswith(">"):
                    buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                    i += 1
                out.append("<blockquote>\n" + self.blocks(buf) + "\n</blockquote>")
                continue
            # table
            if s.startswith("|") and i + 1 < n and re.match(r"^\|?\s*:?-{2,}", lines[i + 1].strip()):
                rows = []
                while i < n and lines[i].strip().startswith("|"):
                    rows.append(lines[i].strip())
                    i += 1
                out.append(self.table(rows))
                continue
            # lists
            if re.match(r"^([-*+]|\d+[.)])\s+", s):
                block, i = self.take_list(lines, i)
                out.append(block)
                continue
            # lone image = figure
            m = re.match(r'^!\[([^\]]*)\]\(\s*([^)\s]+)(?:\s+"([^"]*)")?\s*\)$', s)
            if m:
                alt, src, cap = m.group(1), m.group(2), m.group(3)
                href = self.add_image(src)
                cap_html = f"<figcaption>{self.inline(cap)}</figcaption>" if cap else ""
                out.append(f'<figure class="figure"><img src="{esc(href)}" alt="{esc(alt)}"/>{cap_html}</figure>')
                i += 1
                continue
            # paragraph
            buf = []
            while i < n and lines[i].strip() and not self.starts_block(lines[i], lines[i + 1] if i + 1 < n else ""):
                buf.append(lines[i])
                i += 1
            if not buf:  # safety: unknown construct, emit as paragraph
                buf.append(lines[i])
                i += 1
            parts = []
            for j, b in enumerate(buf):
                hard = b.endswith("  ") or b.endswith("\\")
                b = b.rstrip("\\").strip()
                parts.append(self.inline(b) + ("<br/>" if hard and j < len(buf) - 1 else ""))
            out.append("<p>" + " ".join(parts).replace("<br/> ", "<br/>") + "</p>")
        return "\n".join(out)

    @staticmethod
    def starts_block(line: str, nxt: str) -> bool:
        s = line.strip()
        return bool(re.match(r"^(#{1,6}\s|```|~~~|>|:::|\\pagebreak|<!-- pagebreak|!\[[^\]]*\]\([^)]*\)$)", s)
                    or re.match(r"^([-*+]|\d+[.)])\s+", s)
                    or re.match(r"^(\*\s*){3,}$|^(-\s*){3,}$", s)
                    or (s.startswith("|") and re.match(r"^\|?\s*:?-{2,}", nxt.strip())))

    def take_list(self, lines, i):
        n = len(lines)
        first = lines[i]
        indent = len(first) - len(first.lstrip())
        ordered = bool(re.match(r"^\s*\d+[.)]\s", first))
        start = None
        if ordered:
            start = int(re.match(r"^\s*(\d+)", first).group(1))
        items: list[list[str]] = []
        while i < n:
            line = lines[i]
            if not line.strip():
                # blank line: continue the list only if the next line is still part of it
                if i + 1 < n and (len(lines[i + 1]) - len(lines[i + 1].lstrip()) > indent
                                  or re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[i + 1]) and len(lines[i + 1]) - len(lines[i + 1].lstrip()) == indent):
                    items[-1].append("")
                    i += 1
                    continue
                break
            cur_indent = len(line) - len(line.lstrip())
            m = re.match(r"^\s*([-*+]|\d+[.)])\s+(.*)$", line)
            if m and cur_indent == indent:
                items.append([m.group(2)])
            elif cur_indent > indent and items:
                items[-1].append(line[indent + 2:] if len(line) > indent + 2 else line.strip())
            elif m and cur_indent < indent:
                break
            elif items and not m:
                items[-1].append(line.strip())  # lazy continuation
            else:
                break
            i += 1
        tag = "ol" if ordered else "ul"
        attr = f' start="{start}"' if ordered and start not in (None, 1) else ""
        html_items = []
        for it in items:
            head, rest = it[0], it[1:]
            task = re.match(r"^\[( |x|X)\]\s+(.*)$", head)
            if task:
                mark = "☑" if task.group(1).lower() == "x" else "☐"
                head = f"{mark} {task.group(2)}"
            sub = ""
            if any(r.strip() for r in rest):
                # nested content
                nested = [r for r in rest]
                first_nested = next((k for k, r in enumerate(nested) if re.match(r"^\s*([-*+]|\d+[.)])\s+", r)), None)
                if first_nested is not None:
                    cont = " ".join(r.strip() for r in nested[:first_nested] if r.strip())
                    if cont:
                        head += " " + cont
                    sub = self.blocks(nested[first_nested:])
                else:
                    head += " " + " ".join(r.strip() for r in nested if r.strip())
            html_items.append(f"<li>{self.inline(head)}{sub}</li>")
        return f"<{tag}{attr}>" + "".join(html_items) + f"</{tag}>", i

    def table(self, rows: list[str]) -> str:
        def cells(r):
            r = r.strip().strip("|")
            return [c.strip() for c in re.split(r"(?<!\\)\|", r)]

        head = cells(rows[0])
        aligns = []
        for c in cells(rows[1]):
            if c.startswith(":") and c.endswith(":"):
                aligns.append("center")
            elif c.endswith(":"):
                aligns.append("end")
            elif c.startswith(":"):
                aligns.append("start")
            else:
                aligns.append("")
        def td(tag, c, k):
            a = aligns[k] if k < len(aligns) else ""
            cls = f' class="al-{a}"' if a else ""
            return f"<{tag}{cls}>{self.inline(c)}</{tag}>"
        out = ['<div class="table-wrap"><table>', "<thead><tr>" + "".join(td("th", c, k) for k, c in enumerate(head)) + "</tr></thead>", "<tbody>"]
        for r in rows[2:]:
            out.append("<tr>" + "".join(td("td", c, k) for k, c in enumerate(cells(r))) + "</tr>")
        out.append("</tbody></table></div>")
        return "\n".join(out)


# ====================================================================== input loading

def parse_front_matter(text: str) -> tuple[dict, str]:
    meta: dict = {}
    if text.startswith("﻿"):
        text = text[1:]
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return meta, text
    for line in m.group(1).split("\n"):
        if not line.strip() or line.strip().startswith("#"):
            continue
        k, _, v = line.partition(":")
        k, v = k.strip().lower(), v.strip().strip('"').strip("'")
        if k:
            meta[k] = v
    return meta, text[m.end():]


def split_chapters(body: str) -> list[dict]:
    """Split one Markdown body on level-1 headings (outside code fences)."""
    sections, cur, in_code = [], [], False
    for line in body.split("\n"):
        if line.strip().startswith(("```", "~~~")):
            in_code = not in_code
        if not in_code and re.match(r"^#\s+", line) and any(l.strip() for l in cur):
            sections.append("\n".join(cur))
            cur = []
        cur.append(line)
    if any(l.strip() for l in cur):
        sections.append("\n".join(cur))
    return [{"markdown": s} for s in sections]


LIST_KEYS = {"subjects", "keywords", "contributors", "embed_fonts"}


def typed(v: str):
    low = v.lower()
    if low in ("true", "yes", "نعم"):
        return True
    if low in ("false", "no", "لا"):
        return False
    if re.fullmatch(r"\d+", v):
        return int(v)
    return v


def load_book(src: Path) -> tuple[dict, Path]:
    if src.is_dir():
        cfg_path = src / "book.json"
        if not cfg_path.exists():
            sys.exit(f"No book.json in {src}")
        book = json.loads(cfg_path.read_text(encoding="utf-8"))
        base = src
        secs = []
        for s in book.get("sections") or book.get("chapters") or []:
            if isinstance(s, str):
                s = {"file": s}
            secs.append(s)
        book["sections"] = secs
        return book, base
    text = src.read_text(encoding="utf-8")
    meta, body = parse_front_matter(text)
    book = {k: typed(v) if k not in ("title", "subtitle", "author", "isbn", "series", "series_number") else v for k, v in meta.items()}
    for k in LIST_KEYS:
        if isinstance(book.get(k), str):
            book[k] = [x.strip() for x in re.split(r"[,،]", book[k]) if x.strip()]
    if book.get("series") and not isinstance(book["series"], dict):
        book["series"] = {"name": book["series"], "number": book.get("series_number") or book.get("volume") or ""}
    book["sections"] = split_chapters(body)
    return book, src.parent


# ====================================================================== EPUB writing

XHTML_HEAD = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{lang}" xml:lang="{lang}" dir="{dir}">
<head>
<meta charset="UTF-8"/>
<title>{title}</title>
<link rel="stylesheet" type="text/css" href="../styles/book.css"/>
</head>
<body class="{body_class}"{body_type}>
"""


def page(lang, direction, title, body, body_class="", body_type="") -> str:
    bt = f' epub:type="{body_type}"' if body_type else ""
    return XHTML_HEAD.format(lang=esc(lang), dir=direction, title=esc(title), body_class=esc(body_class), body_type=bt) + body + "\n</body>\n</html>\n"


TRANSLIT = dict(zip("ابتثجحخدذرزسشصضطظعغفقكلمنهويىةأإآؤئءپچژگکی",
                    ["a", "b", "t", "th", "j", "h", "kh", "d", "dh", "r", "z", "s", "sh", "s", "d", "t", "z", "a", "gh",
                     "f", "q", "k", "l", "m", "n", "h", "w", "y", "a", "a", "a", "i", "aa", "w", "y", "", "p", "ch", "zh",
                     "g", "k", "y"]))


def slugify(text: str) -> str:
    """ASCII file name: tools such as Java (EPUBCheck) and some uploaders choke on others."""
    import unicodedata
    t = "".join(TRANSLIT.get(ch, ch) for ch in text.strip().lower())
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return s[:60].rstrip("-") or "book"


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def first_heading(md: str) -> tuple[str, dict]:
    m = re.search(r"^#{1,2}\s+(.*?)\s*$", md, re.M)
    if not m:
        return "", {}
    txt = m.group(1)
    attrs = {}
    am = re.search(r"\{([^}]*)\}\s*$", txt)
    if am:
        for part in am.group(1).split():
            if "=" in part:
                k, v = part.split("=", 1)
                attrs[k.strip()] = v.strip().strip('"')
            else:
                attrs[part.strip().lstrip(".")] = True
        txt = txt[:am.start()].strip()
    return txt, attrs


def maybe_make_cover(book: dict, base: Path, workdir: Path) -> Path | None:
    try:
        sys.path.insert(0, str(HERE))
        import make_cover  # noqa
    except Exception as e:  # pragma: no cover
        print(f"  ! cover script unavailable: {e}", file=sys.stderr)
        return None
    series = book.get("series") or {}
    args = ["--title", book.get("title", ""), "--out", str(workdir / "cover.jpg")]
    for flag, key in (("--subtitle", "subtitle"), ("--author", "author"), ("--niche", "niche"), ("--lang", "language"),
                      ("--age", "age"), ("--publisher", "publisher"), ("--layout", "cover_layout"),
                      ("--palette", "cover_palette"), ("--pick", "cover_variant")):
        if book.get(key):
            args += [flag, str(book[key])]
    if isinstance(series, dict) and series.get("name"):
        args += ["--series", str(series["name"])]
        if series.get("number"):
            args += ["--number", str(series["number"])]
    if book.get("cover_art"):
        args += ["--art", str((base / book["cover_art"]).resolve())]
    try:
        res = make_cover.build(make_cover.parser().parse_args(args))
    except Exception as e:
        print(f"  ! could not draw the cover: {e}", file=sys.stderr)
        return None
    return Path(res["files"][0]) if res.get("files") else None


def build(src: Path, out: Path | None = None, make_cover_flag=True, validate=True) -> Path:
    book, base = load_book(src)
    title = book.get("title") or "Untitled"
    lang = book.get("language") or book.get("lang") or ""
    if not lang:
        sys.path.insert(0, str(HERE))
        try:
            import textshape
            lang = textshape.guess_lang(title)
        except Exception:
            lang = "en"
    rtl = lang_base(lang) in RTL_LANGS
    direction = book.get("direction") if book.get("direction") in ("rtl", "ltr") else ("rtl" if rtl else "ltr")
    lab = labels(lang)
    lab.update(book.get("labels") or {})
    author = book.get("author") or ""
    theme = book.get("theme") or "default"
    body_class = f"theme-{theme}"

    work = Path(tempfile.mkdtemp(prefix="epub_"))
    oebps = work / "OEBPS"
    for d in ("text", "images", "styles", "fonts"):
        (oebps / d).mkdir(parents=True, exist_ok=True)

    manifest: list[tuple[str, str, str, str]] = []  # id, href, media, properties
    spine: list[tuple[str, bool]] = []
    toc_entries: list[dict] = []
    images: list[tuple[Path, str]] = []

    # ---------- stylesheet (+ fonts)
    css = CSS_FILE.read_text(encoding="utf-8") if CSS_FILE.exists() else ""
    font_css = []
    for i, f in enumerate(book.get("embed_fonts") or []):
        fp = Path(f)
        if not fp.is_absolute():
            cand = [base / f, SKILL / "assets" / "fonts" / f]
            fp = next((c for c in cand if c.exists()), cand[0])
        if not fp.exists():
            print(f"  ! font not found: {f}", file=sys.stderr)
            continue
        shutil.copy(fp, oebps / "fonts" / fp.name)
        manifest.append((f"font{i}", f"fonts/{fp.name}", FONT_TYPES.get(fp.suffix.lower(), "font/ttf"), ""))
        fam = re.sub(r"[-_](Regular|Bold|Medium|Variable|Italic).*$", "", fp.stem)
        weight = "bold" if "Bold" in fp.stem else "normal"
        font_css.append(f'@font-face {{ font-family: "{fam}"; src: url(../fonts/{fp.name}); font-weight: {weight}; font-style: normal; }}')
    if font_css:
        fam0 = re.sub(r"[-_](Regular|Bold|Medium|Variable|Italic).*$", "", Path(book["embed_fonts"][0]).stem)
        font_css.append(f'body {{ font-family: "{fam0}", serif; }}')
    (oebps / "styles" / "book.css").write_text("\n".join(font_css) + "\n" + css + "\n" + (book.get("extra_css") or ""), encoding="utf-8")
    manifest.append(("css", "styles/book.css", "text/css", ""))

    # ---------- cover
    cover_path = None
    project_dir = src if src.is_dir() else src.parent
    if not book.get("cover"):
        for name in ("cover.jpg", "cover.jpeg", "cover.png"):
            if (project_dir / name).exists():
                book["cover"] = name
                break
    if book.get("cover") in (False, "none", "no", "false"):
        book["cover"] = False
        make_cover_flag = False
    if book.get("cover"):
        cp = (base / book["cover"]).resolve()
        cover_path = cp if cp.exists() else None
        if not cover_path:
            print(f"  ! cover not found: {book['cover']}", file=sys.stderr)
    if not cover_path and make_cover_flag and book.get("cover", True) is not False:
        cover_path = maybe_make_cover(book, base, work)
        if cover_path:
            keep = project_dir / f"cover{cover_path.suffix}"
            if not keep.exists():
                shutil.copy(cover_path, keep)
                print(f"  cover drawn: {keep}  (delete it to draw a new one on the next build)")
    if cover_path:
        ext = cover_path.suffix.lower()
        shutil.copy(cover_path, oebps / "images" / f"cover{ext}")
        manifest.append(("cover-image", f"images/cover{ext}", IMAGE_TYPES.get(ext, "image/jpeg"), "cover-image"))
        w, h = image_size(cover_path) or (1600, 2560)
        body = (f'<div class="cover-page"><svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'version="1.1" width="100%" height="100%" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet">'
                f'<image width="{w}" height="{h}" xlink:href="../images/cover{ext}"/></svg></div>')
        (oebps / "text" / "cover.xhtml").write_text(page(lang, direction, lab["cover"], body, "cover", "cover"), encoding="utf-8")
        manifest.append(("cover", "text/cover.xhtml", "application/xhtml+xml", "svg"))
        spine.append(("cover", True))

    # ---------- title page
    series = book.get("series") or {}
    if isinstance(series, str):
        series = {"name": series}
    ser_line = ""
    if series.get("name"):
        ser_line = f'<p class="tp-series">{esc(series["name"])}' + (f' · {esc(lab["part"])} {esc(series["number"])}' if series.get("number") else "") + "</p>"
    tp = ['<section class="titlepage" epub:type="titlepage">', ser_line,
          f'<h1 class="tp-title">{esc(title)}</h1>']
    if book.get("subtitle"):
        tp.append(f'<p class="tp-subtitle">{esc(book["subtitle"])}</p>')
    tp.append('<div class="tp-ornament">❖</div>')
    if author:
        tp.append(f'<p class="tp-author">{esc(author)}</p>')
    if book.get("publisher"):
        tp.append(f'<p class="tp-publisher">{esc(book["publisher"])}</p>')
    tp.append("</section>")
    (oebps / "text" / "titlepage.xhtml").write_text(page(lang, direction, lab["title_page"], "\n".join(x for x in tp if x), body_class + " front"), encoding="utf-8")
    manifest.append(("titlepage", "text/titlepage.xhtml", "application/xhtml+xml", ""))
    spine.append(("titlepage", True))

    # ---------- copyright page
    year = (book.get("date") or str(dt.date.today()))[:4]
    cr = ['<section class="copyright" epub:type="copyright-page">',
          f"<p><strong>{esc(title)}</strong></p>"]
    if author:
        cr.append(f"<p>© {esc(year)} {esc(author)}</p>")
    cr.append(f"<p>{esc(book.get('rights') or lab['rights'])}</p>")
    if book.get("isbn"):
        cr.append(f"<p>ISBN: {esc(book['isbn'])}</p>")
    if book.get("publisher"):
        cr.append(f"<p>{esc(book['publisher'])}</p>")
    cr.append(f"<p>{esc(book.get('edition') or lab['edition'])} · {esc(year)}</p>")
    if book.get("copyright_note"):
        cr.append(f"<p>{esc(book['copyright_note'])}</p>")
    cr.append("</section>")
    (oebps / "text" / "copyright.xhtml").write_text(page(lang, direction, lab["copyright"], "\n".join(cr), body_class + " front"), encoding="utf-8")
    manifest.append(("copyright", "text/copyright.xhtml", "application/xhtml+xml", ""))
    spine.append(("copyright", True))

    # ---------- dedication (short text from settings)
    if book.get("dedication"):
        body = f'<section class="dedication" epub:type="dedication"><p>{esc(book["dedication"])}</p></section>'
        (oebps / "text" / "dedication.xhtml").write_text(page(lang, direction, "—", body, body_class + " front"), encoding="utf-8")
        manifest.append(("dedication", "text/dedication.xhtml", "application/xhtml+xml", ""))
        spine.append(("dedication", True))

    nav_spine_index = len(spine)  # nav page goes here (visible table of contents)

    # ---------- sections
    first_body_href = None
    current_part = None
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
                md_text = None
                body_html = m.group(1) if m else raw
                heads = [(int(h[0]), h[1], strip_tags(h[2])) for h in re.findall(r"<h([1-3])[^>]*id=\"([^\"]+)\"[^>]*>(.*?)</h\1>", body_html, re.S)]
                conv = None
            else:
                md_text = raw
        htitle, attrs = first_heading(md_text) if md_text is not None else ("", {})
        stype = sec.get("type") or attrs.get("type") or "chapter"
        if stype not in SECTION_TYPES:
            stype = "chapter"
        in_toc = not (sec.get("notoc") or attrs.get("notoc"))
        sec_title = sec.get("title") or htitle or (heads[0][2] if md_text is None and heads else f"{k}")
        if md_text is not None:
            conv = MD(sid, images, sec_base, base)
            conv.notes_label = lab["notes"]
            body_html = conv.convert(md_text)
            heads = conv.heads
        role = {"chapter": "doc-chapter", "part": "doc-part", "introduction": "doc-introduction", "preface": "doc-preface",
                "foreword": "doc-foreword", "prologue": "doc-prologue", "epilogue": "doc-epilogue", "conclusion": "doc-conclusion",
                "appendix": "doc-appendix", "glossary": "doc-glossary", "bibliography": "doc-bibliography",
                "acknowledgments": "doc-acknowledgments", "dedication": "doc-dedication", "epigraph": "doc-epigraph",
                "afterword": "doc-afterword", "index": "doc-index", "colophon": "doc-colophon", "abstract": "doc-abstract"}.get(stype, "")
        role_attr = f' role="{role}"' if role else ""
        cls = f"sec sec-{stype.replace(':', '-')}"
        body = f'<section class="{cls}" epub:type="{stype}"{role_attr} id="{sid}">\n{body_html}\n</section>'
        props = []
        if conv and conv.has_svg or (md_text is None and "<svg" in body_html):
            props.append("svg")
        if conv and conv.has_math or (md_text is None and "<math" in body_html):
            props.append("mathml")
        if re.search(r'src="https?:', body_html):
            props.append("remote-resources")
        href = f"text/{sid}.xhtml"
        (oebps / href).write_text(page(lang, direction, strip_tags(sec_title), body, body_class + (" part" if stype == "part" else "")), encoding="utf-8")
        manifest.append((sid, href, "application/xhtml+xml", " ".join(p for p in props if p)))
        spine.append((sid, True))
        if first_body_href is None and stype not in FRONT_TYPES:
            first_body_href = href
        if in_toc:
            subs = [{"title": strip_tags(t), "href": f"{href}#{hid}", "children": []} for (lvl, hid, t) in heads if lvl == 2] if book.get("toc_depth", 2) >= 2 else []
            entry = {"title": strip_tags(sec_title), "href": href, "children": subs}
            if stype == "part":
                current_part = entry
                toc_entries.append(entry)
            elif current_part is not None and stype not in BACK_TYPES:
                current_part["children"].append(entry)
            else:
                if stype in BACK_TYPES:
                    current_part = None
                toc_entries.append(entry)

    # ---------- images
    missing = []
    for path, href in images:
        if not path.exists():
            missing.append(str(path))
            continue
        name = href.split("/")[-1]
        shutil.copy(path, oebps / "images" / name)
        ext = path.suffix.lower()
        if ext == ".webp":
            print(f"  ! {name}: WebP is not shown by older readers or Kindle; prefer JPG/PNG", file=sys.stderr)
        manifest.append((f"img{len(manifest)}", f"images/{name}", IMAGE_TYPES.get(ext, mimetypes.guess_type(name)[0] or "application/octet-stream"), ""))
    for m in missing:
        print(f"  ! image not found: {m}", file=sys.stderr)

    # ---------- nav + ncx
    def nav_ol(entries, depth=0):
        if not entries:
            return ""
        items = []
        for e in entries:
            items.append(f'<li><a href="{esc(e["href"].replace("text/", ""))}">{esc(e["title"])}</a>{nav_ol(e["children"], depth + 1)}</li>')
        return "<ol>" + "".join(items) + "</ol>"

    landmarks = []
    if cover_path:
        landmarks.append(f'<li><a epub:type="cover" href="cover.xhtml">{esc(lab["cover"])}</a></li>')
    landmarks.append(f'<li><a epub:type="toc" href="nav.xhtml#toc">{esc(lab["toc"])}</a></li>')
    if first_body_href:
        landmarks.append(f'<li><a epub:type="bodymatter" href="{first_body_href.replace("text/", "")}">{esc(lab["start"])}</a></li>')
    nav_body = (f'<nav epub:type="toc" id="toc" role="doc-toc"><h1 class="toc-title">{esc(lab["toc"])}</h1>{nav_ol(toc_entries)}</nav>\n'
                f'<nav epub:type="landmarks" id="landmarks" hidden=""><h2>{esc(lab["landmarks"])}</h2><ol>{"".join(landmarks)}</ol></nav>')
    (oebps / "text" / "nav.xhtml").write_text(page(lang, direction, lab["toc"], nav_body, body_class + " toc-page"), encoding="utf-8")
    manifest.insert(1, ("nav", "text/nav.xhtml", "application/xhtml+xml", "nav"))
    if book.get("toc_page", True):
        spine.insert(nav_spine_index, ("nav", True))

    ident = book.get("identifier") or ""
    if book.get("isbn") and not ident:
        ident = "urn:isbn:" + re.sub(r"[^0-9Xx]", "", book["isbn"])
    if not ident:
        ident = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"epub-book:{title}:{author}:{series.get('name', '')}:{series.get('number', '')}"))

    play = [0]

    def ncx_points(entries):
        out = []
        for e in entries:
            play[0] += 1
            out.append(f'<navPoint id="np{play[0]}" playOrder="{play[0]}"><navLabel><text>{esc(e["title"])}</text></navLabel>'
                       f'<content src="{esc(e["href"])}"/>{ncx_points(e["children"])}</navPoint>')
        return "".join(out)

    depth = 1 + max([1 if e["children"] else 0 for e in toc_entries] or [0])
    ncx = f"""<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="{esc(lang)}">
<head><meta name="dtb:uid" content="{esc(ident)}"/><meta name="dtb:depth" content="{depth}"/><meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head>
<docTitle><text>{esc(title)}</text></docTitle>
<navMap>{ncx_points(toc_entries)}</navMap>
</ncx>
"""
    (oebps / "toc.ncx").write_text(ncx, encoding="utf-8")
    manifest.append(("ncx", "toc.ncx", "application/x-dtbncx+xml", ""))

    # ---------- OPF
    modified = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    md = [f'<dc:identifier id="bookid">{esc(ident)}</dc:identifier>',
          f"<dc:title id=\"t1\">{esc(title)}</dc:title>",
          '<meta refines="#t1" property="title-type">main</meta>']
    if book.get("subtitle"):
        md += [f'<dc:title id="t2">{esc(book["subtitle"])}</dc:title>', '<meta refines="#t2" property="title-type">subtitle</meta>']
    md.append(f"<dc:language>{esc(lang)}</dc:language>")
    if author:
        md += [f'<dc:creator id="creator">{esc(author)}</dc:creator>', '<meta refines="#creator" property="role" scheme="marc:relators">aut</meta>']
    for c in book.get("contributors") or []:
        md.append(f"<dc:contributor>{esc(c)}</dc:contributor>")
    if book.get("publisher"):
        md.append(f"<dc:publisher>{esc(book['publisher'])}</dc:publisher>")
    md.append(f"<dc:date>{esc(book.get('date') or dt.date.today().isoformat())}</dc:date>")
    if book.get("description"):
        md.append(f"<dc:description>{esc(book['description'])}</dc:description>")
    for s in (book.get("subjects") or book.get("keywords") or []):
        md.append(f"<dc:subject>{esc(s)}</dc:subject>")
    md.append(f"<dc:rights>{esc(book.get('rights') or lab['rights'])}</dc:rights>")
    md.append(f'<meta property="dcterms:modified">{modified}</meta>')
    if series.get("name"):
        md += [f'<meta property="belongs-to-collection" id="series">{esc(series["name"])}</meta>',
               '<meta refines="#series" property="collection-type">series</meta>']
        if series.get("number"):
            md.append(f'<meta refines="#series" property="group-position">{esc(series["number"])}</meta>')
        md.append(f'<meta name="calibre:series" content="{esc(series["name"])}"/>')
        if series.get("number"):
            md.append(f'<meta name="calibre:series_index" content="{esc(series["number"])}"/>')
    has_images = bool(images) or bool(cover_path)
    md += ['<meta property="schema:accessMode">textual</meta>']
    if images:
        md += ['<meta property="schema:accessMode">visual</meta>']
    md += ['<meta property="schema:accessModeSufficient">textual</meta>',
           '<meta property="schema:accessibilityFeature">structuralNavigation</meta>',
           '<meta property="schema:accessibilityFeature">tableOfContents</meta>',
           '<meta property="schema:accessibilityFeature">readingOrder</meta>']
    if images:
        md.append('<meta property="schema:accessibilityFeature">alternativeText</meta>')
    md += ['<meta property="schema:accessibilityHazard">none</meta>',
           f'<meta property="schema:accessibilitySummary">{esc(book.get("accessibility_summary") or "Structured headings, a navigable table of contents" + (", and text alternatives for images." if has_images else "."))}</meta>']
    if cover_path:
        md.append('<meta name="cover" content="cover-image"/>')

    man_xml = "\n    ".join(
        f'<item id="{i}" href="{esc(h)}" media-type="{m}"' + (f' properties="{p}"' if p else "") + "/>" for i, h, m, p in manifest)
    ppd = ' page-progression-direction="rtl"' if direction == "rtl" else ' page-progression-direction="ltr"'
    spine_xml = "\n    ".join(f'<itemref idref="{i}"' + ("" if lin else ' linear="no"') + "/>" for i, lin in spine)
    guide = []
    if cover_path:
        guide.append(f'<reference type="cover" title="{esc(lab["cover"])}" href="text/cover.xhtml"/>')
    guide.append(f'<reference type="toc" title="{esc(lab["toc"])}" href="text/nav.xhtml"/>')
    if first_body_href:
        guide.append(f'<reference type="text" title="{esc(lab["start"])}" href="{first_body_href}"/>')
    opf = f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="{esc(lang)}" dir="{direction}">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    {chr(10).join('    ' + x for x in md).strip()}
  </metadata>
  <manifest>
    {man_xml}
  </manifest>
  <spine toc="ncx"{ppd}>
    {spine_xml}
  </spine>
  <guide>
    {''.join(guide)}
  </guide>
</package>
"""
    (oebps / "content.opf").write_text(opf, encoding="utf-8")
    (work / "META-INF").mkdir(exist_ok=True)
    (work / "META-INF" / "container.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        '  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>\n</container>\n', encoding="utf-8")

    # ---------- zip
    if out is None:
        out_dir = src if src.is_dir() else src.parent
        name = book.get("output") or (slugify(title) + (f"-{series['number']}" if series.get("number") else ""))
        out = out_dir / f"{name}.epub"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for top in ("META-INF", "OEBPS"):
            for f in sorted((work / top).rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(work).as_posix(), compress_type=zipfile.ZIP_DEFLATED)
    shutil.rmtree(work, ignore_errors=True)
    print(f"EPUB written: {out}  ({out.stat().st_size // 1024} KB, {len(book['sections'])} sections, {len(images)} images, lang={lang}, dir={direction})")
    if validate:
        try:
            sys.path.insert(0, str(HERE))
            import validate_epub
            validate_epub.main([str(out)])
        except SystemExit:
            pass
        except Exception as e:  # pragma: no cover
            print(f"  (validation skipped: {e})")
    return out


def image_size(path: Path):
    """Width/height of a JPEG or PNG without Pillow."""
    try:
        data = path.read_bytes()
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        if data[:2] == b"\xff\xd8":
            i = 2
            while i < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xC0, 0xC1, 0xC2):
                    return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
                i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
        if path.suffix.lower() == ".svg":
            m = re.search(rb'viewBox="\s*[\d.]+\s+[\d.]+\s+([\d.]+)\s+([\d.]+)', data)
            if m:
                return int(float(m.group(1))), int(float(m.group(2)))
    except Exception:
        pass
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="book.md (with front matter) or a folder holding book.json")
    ap.add_argument("--out", help="output .epub path")
    ap.add_argument("--no-cover", action="store_true")
    ap.add_argument("--no-validate", action="store_true")
    a = ap.parse_args(argv)
    src = Path(a.source).resolve()
    if not src.exists():
        sys.exit(f"Not found: {src}")
    build(src, Path(a.out).resolve() if a.out else None, not a.no_cover, not a.no_validate)


if __name__ == "__main__":
    main()
