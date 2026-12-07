"""Shared helpers: languages, fonts and right-to-left text drawing for the cover and chart scripts.

Only the standard library is needed to import this module. Pillow is needed only by the
functions that draw (load_font, text_width, draw_text, wrap_balanced).

Arabic script needs shaping (joined letter forms) and right-to-left ordering. Pillow does that
by itself when it was built with libraqm. When it was not (common on Windows and in some
sandboxes), this module shapes Arabic with a small built-in table of presentation forms and
reorders the line itself, and it switches to a bundled font that carries those forms.
"""
from __future__ import annotations

import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
FONTS_DIR = HERE.parent / "assets" / "fonts"

RTL_LANGS = {"ar", "he", "fa", "ur", "ps", "sd", "ug", "yi", "dv", "ckb", "ku-arab", "arc", "syr"}


def lang_base(lang: str) -> str:
    return (lang or "en").strip().lower().replace("_", "-").split("-")[0]


def is_rtl_lang(lang: str) -> bool:
    lang = (lang or "").lower()
    return lang in RTL_LANGS or lang_base(lang) in RTL_LANGS


_RTL_CHAR = re.compile(r"[֐-ࣿיִ-﷿ﹰ-﻿]")
_ARABIC_CHAR = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]")


def has_rtl(text: str) -> bool:
    return bool(_RTL_CHAR.search(text or ""))


def has_arabic(text: str) -> bool:
    return bool(_ARABIC_CHAR.search(text or ""))


def guess_lang(text: str) -> str:
    """Rough guess of a title's language, used only when no language was given."""
    if has_arabic(text):
        if re.search(r"[پچژگ]", text):
            return "fa"
        return "ar"
    if re.search(r"[֐-׿]", text):
        return "he"
    if re.search(r"[àâçéèêëîïôûùüÿœæ]", text.lower()):
        return "fr"
    if re.search(r"[ñ¿¡]", text.lower()):
        return "es"
    if re.search(r"[äöüß]", text.lower()):
        return "de"
    return "en"


# ---------------------------------------------------------------- fonts

# Logical font name -> (file, variable-font weight or None)
FONT_FILES = {
    "amiri": ("Amiri-Regular.ttf", None),
    "amiri-bold": ("Amiri-Bold.ttf", None),
    "ruqaa": ("ArefRuqaa-Bold.ttf", None),
    "lalezar": ("Lalezar-Regular.ttf", None),
    "baloo": ("BalooBhaijaan2-Variable.ttf", 800),
    "baloo-medium": ("BalooBhaijaan2-Variable.ttf", 600),
    "playfair": ("PlayfairDisplay-Variable.ttf", 800),
    "playfair-regular": ("PlayfairDisplay-Variable.ttf", 500),
    "kufi": ("ReemKufi-Variable.ttf", 700),
    "readex": ("ReadexPro-Bold.ttf", None),
    "readex-medium": ("ReadexPro-Medium.ttf", None),
    "crimson": ("CrimsonText-Regular.ttf", None),
    "crimson-italic": ("CrimsonText-Italic.ttf", None),
    "crimson-bold": ("CrimsonText-Bold.ttf", None),
}

# Fonts without Arabic glyphs, and fonts without the presentation forms the built-in shaper
# emits. Used to pick a safe substitute.
NO_ARABIC = {"playfair", "playfair-regular", "crimson", "crimson-italic", "crimson-bold"}
# (checked with fontTools: only Amiri and the patched Readex Pro carry every form the shaper uses)
NO_PRESENTATION_FORMS = {"ruqaa", "baloo", "baloo-medium", "kufi", "lalezar"}
FALLBACK_FOR = {"ruqaa": "amiri-bold", "baloo": "readex", "baloo-medium": "readex-medium", "lalezar": "readex",
                "kufi": "readex", "playfair": "amiri-bold", "playfair-regular": "amiri",
                "crimson": "amiri", "crimson-italic": "amiri", "crimson-bold": "amiri-bold"}


def raqm_available() -> bool:
    try:
        from PIL import features
        return bool(features.check("raqm"))
    except Exception:
        return False


def resolve_font_name(name: str, text: str) -> str:
    """Pick a font that can actually draw `text` with the shaping we have."""
    name = name if name in FONT_FILES else "readex"
    if has_arabic(text):
        if name in NO_ARABIC:
            name = FALLBACK_FOR[name]
        if not raqm_available() and name in NO_PRESENTATION_FORMS:
            name = FALLBACK_FOR[name]
    return name


@lru_cache(maxsize=256)
def load_font(name: str, size: int):
    from PIL import ImageFont

    file, weight = FONT_FILES.get(name, FONT_FILES["readex"])
    path = os.environ.get("EPUB_SKILL_FONTS_DIR") and Path(os.environ["EPUB_SKILL_FONTS_DIR"]) / file
    if not path or not path.exists():
        path = FONTS_DIR / file
    engine = ImageFont.Layout.RAQM if raqm_available() else ImageFont.Layout.BASIC
    font = ImageFont.truetype(str(path), size, layout_engine=engine)
    if weight:
        try:
            font.set_variation_by_axes([weight])
        except Exception:
            pass
    font.ts_name = name
    return font


def scaled_font(font, s: float):
    """The same face `s` times larger (covers drawn at print resolution measure in logical pixels)."""
    name = getattr(font, "ts_name", None)
    if name is None or s == 1:
        return font
    return load_font(name, max(1, round(font.size * s)))


# ---------------------------------------------------------------- built-in Arabic shaper

# letter: (isolated, final, initial, medial); initial/medial None = does not join forward.
_FORMS = {
    "ء": ("ﺀ", None, None, None),
    "آ": ("ﺁ", "ﺂ", None, None),
    "أ": ("ﺃ", "ﺄ", None, None),
    "ؤ": ("ﺅ", "ﺆ", None, None),
    "إ": ("ﺇ", "ﺈ", None, None),
    "ئ": ("ﺉ", "ﺊ", "ﺋ", "ﺌ"),
    "ا": ("ﺍ", "ﺎ", None, None),
    "ب": ("ﺏ", "ﺐ", "ﺑ", "ﺒ"),
    "ة": ("ﺓ", "ﺔ", None, None),
    "ت": ("ﺕ", "ﺖ", "ﺗ", "ﺘ"),
    "ث": ("ﺙ", "ﺚ", "ﺛ", "ﺜ"),
    "ج": ("ﺝ", "ﺞ", "ﺟ", "ﺠ"),
    "ح": ("ﺡ", "ﺢ", "ﺣ", "ﺤ"),
    "خ": ("ﺥ", "ﺦ", "ﺧ", "ﺨ"),
    "د": ("ﺩ", "ﺪ", None, None),
    "ذ": ("ﺫ", "ﺬ", None, None),
    "ر": ("ﺭ", "ﺮ", None, None),
    "ز": ("ﺯ", "ﺰ", None, None),
    "س": ("ﺱ", "ﺲ", "ﺳ", "ﺴ"),
    "ش": ("ﺵ", "ﺶ", "ﺷ", "ﺸ"),
    "ص": ("ﺹ", "ﺺ", "ﺻ", "ﺼ"),
    "ض": ("ﺽ", "ﺾ", "ﺿ", "ﻀ"),
    "ط": ("ﻁ", "ﻂ", "ﻃ", "ﻄ"),
    "ظ": ("ﻅ", "ﻆ", "ﻇ", "ﻈ"),
    "ع": ("ﻉ", "ﻊ", "ﻋ", "ﻌ"),
    "غ": ("ﻍ", "ﻎ", "ﻏ", "ﻐ"),
    "ف": ("ﻑ", "ﻒ", "ﻓ", "ﻔ"),
    "ق": ("ﻕ", "ﻖ", "ﻗ", "ﻘ"),
    "ك": ("ﻙ", "ﻚ", "ﻛ", "ﻜ"),
    "ل": ("ﻝ", "ﻞ", "ﻟ", "ﻠ"),
    "م": ("ﻡ", "ﻢ", "ﻣ", "ﻤ"),
    "ن": ("ﻥ", "ﻦ", "ﻧ", "ﻨ"),
    "ه": ("ﻩ", "ﻪ", "ﻫ", "ﻬ"),
    "و": ("ﻭ", "ﻮ", None, None),
    "ى": ("ﻯ", "ﻰ", None, None),
    "ي": ("ﻱ", "ﻲ", "ﻳ", "ﻴ"),
    "ـ": ("ـ", "ـ", "ـ", "ـ"),  # tatweel
}
_LAM_ALEF = {"آ": ("ﻵ", "ﻶ"), "أ": ("ﻷ", "ﻸ"),
             "إ": ("ﻹ", "ﻺ"), "ا": ("ﻻ", "ﻼ")}
_MIRROR = {"(": ")", ")": "(", "[": "]", "]": "[", "{": "}", "}": "{", "<": ">", ">": "<",
           "«": "»", "»": "«"}


def _is_mark(ch: str) -> bool:
    return unicodedata.category(ch) == "Mn"


def _joins_forward(ch: str | None) -> bool:
    return bool(ch) and ch in _FORMS and _FORMS[ch][2] is not None


def _shape_arabic(text: str) -> str:
    """Logical-order Arabic -> presentation forms (diacritics dropped)."""
    letters = [c for c in text if not _is_mark(c)]
    out: list[str] = []
    i = 0
    while i < len(letters):
        ch = letters[i]
        if ch not in _FORMS:
            out.append(ch)
            i += 1
            continue
        prev = letters[i - 1] if i > 0 else None
        joined_before = _joins_forward(prev) and out and out[-1] != " "
        nxt = letters[i + 1] if i + 1 < len(letters) else None
        if ch == "ل" and nxt in _LAM_ALEF:
            iso, fin = _LAM_ALEF[nxt]
            out.append(fin if joined_before else iso)
            i += 2
            continue
        iso, fin, ini, med = _FORMS[ch]
        joins_next = ini is not None and nxt in _FORMS
        if joined_before and joins_next:
            out.append(med)
        elif joined_before:
            out.append(fin or iso)
        elif joins_next:
            out.append(ini)
        else:
            out.append(iso)
        i += 1
    return "".join(out)


def _visual_order(text: str) -> str:
    """Reorder one right-to-left line for a renderer that only draws left to right.

    Runs of Latin letters and digits keep their own order; everything else is reversed.
    Good enough for titles and labels, which is all the scripts draw.
    """
    runs = re.findall(r"[A-Za-z0-9À-ɏ][A-Za-z0-9À-ɏ.,:%/\-+' ]*[A-Za-z0-9À-ɏ%]|[A-Za-z0-9À-ɏ]|.", text)
    out = []
    for run in reversed(runs):
        if re.match(r"[A-Za-z0-9À-ɏ]", run):
            out.append(run)
        else:
            out.append("".join(_MIRROR.get(c, c) for c in reversed(run)))
    return "".join(out)


def _try_external_shaper(text: str):
    try:
        import arabic_reshaper  # type: ignore
        from bidi.algorithm import get_display  # type: ignore
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return None


def visual(text: str) -> str:
    """Text as it must be handed to Pillow: unchanged with raqm, shaped+reordered without."""
    if raqm_available() or not has_rtl(text):
        return text
    return visual_forced(text)


def visual_forced(text: str) -> str:
    """Shaped and reordered for a renderer that draws strictly left to right, whatever Pillow can do."""
    if not has_rtl(text):
        return text
    ext = _try_external_shaper(text)
    if ext is not None:
        return ext
    return _visual_order(_shape_arabic(text))


def _kw(text: str) -> dict:
    if raqm_available() and has_rtl(text):
        return {"direction": "rtl"}
    return {}


def text_width(draw, text: str, font) -> float:
    if not text:
        return 0.0
    return draw.textlength(visual(text), font=font, **_kw(text))


def draw_text(draw, xy, text: str, font, fill, anchor="la", **extra):
    """draw.text with shaping handled. anchor: Pillow anchors ('la', 'ma', 'ra', 'mm'...)."""
    draw.text(xy, visual(text), font=font, fill=fill, anchor=anchor, **_kw(text), **extra)


def wrap_words(draw, text: str, font, max_w: float) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and text_width(draw, trial, font) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def wrap_balanced(draw, text: str, font, max_w: float) -> list[str]:
    """Wrap into the fewest lines that fit, then even out line lengths (no lonely last word)."""
    greedy = wrap_words(draw, text, font, max_w)
    n = len(greedy)
    words = text.split()
    if n <= 1 or len(words) > 24:
        return greedy
    best, best_score = greedy, None

    def split(ws, k):
        if k == 1:
            yield [" ".join(ws)]
            return
        for i in range(1, len(ws) - k + 2):
            head = " ".join(ws[:i])
            for rest in split(ws[i:], k - 1):
                yield [head] + rest

    for cand in split(words, n):
        widths = [text_width(draw, ln, font) for ln in cand]
        if max(widths) > max_w:
            continue
        score = max(widths) - min(widths)
        if best_score is None or score < best_score:
            best, best_score = cand, score
    return best


def line_height(font, text: str, gap: float = 1.15) -> int:
    """Distance between baselines. Arabic needs more room than Latin for its tall letters and dots."""
    size = font.size
    if has_arabic(text):
        asc, desc = font.getmetrics()
        return int(max(size * (gap + 0.12), (asc + desc) * 0.86))
    return int(size * gap)


def block_height(font, n_lines: int, lh: int) -> int:
    """Height of n lines drawn from the ascender line of the first one to the descender of the last."""
    asc, desc = font.getmetrics()
    return (n_lines - 1) * lh + asc + desc


def fit_text(draw, text: str, font_name: str, max_w: float, max_h: float, max_lines: int,
             start: int, minimum: int = 24, line_gap: float = 1.15):
    """Largest font size at which `text` fits the box. Returns (font, lines, line_height)."""
    font_name = resolve_font_name(font_name, text)
    size = start
    while True:
        font = load_font(font_name, size)
        lines = wrap_balanced(draw, text, font, max_w)
        lh = line_height(font, text, line_gap)
        too_wide = any(text_width(draw, ln, font) > max_w for ln in lines)
        if (len(lines) <= max_lines and block_height(font, len(lines), lh) <= max_h and not too_wide) or size <= minimum:
            return font, lines, lh
        size = int(size * 0.94)
