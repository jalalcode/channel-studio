#!/usr/bin/env python3
"""Professional book covers by niche (1600x2560 JPG, the ratio stores ask for).

    python make_cover.py --title "عنوان الكتاب" --niche islamic --author "اسم المؤلف" --out cover.jpg
    python make_cover.py --title "The Quiet Engine" --niche novel-thriller --variants 3 --out cover.jpg
    python make_cover.py --list                      # niches, layouts, palettes

Each niche picks a layout (classic, geometric, bold, kids, cinematic, minimal, nature, academic),
palettes and fonts that readers of that niche expect. --art puts an illustration (for example one
made by an image generator, without any text in it) under the typography: the title is always
set by this script, never by the image model, so Arabic and other scripts come out right.

Needs Pillow for JPG output. Without Pillow it writes a simpler SVG cover instead.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textshape as ts  # noqa: E402

W, H = 1600, 2560

# ------------------------------------------------------------------ palettes
P = {
    # deep classic, gold on dark
    "emerald_gold": dict(bg1="#0B3D2E", bg2="#05221A", ink="#F3E3B5", sub="#E9DDC2", accent="#C9A24A", pattern="#2A6B54"),
    "navy_gold": dict(bg1="#13284A", bg2="#081428", ink="#F2E2B6", sub="#DCD3C0", accent="#C9A24A", pattern="#2A4373"),
    "burgundy_gold": dict(bg1="#5E1526", bg2="#300812", ink="#F4E2B8", sub="#EBD9C4", accent="#CFA54F", pattern="#7E2A3E"),
    "teal_copper": dict(bg1="#0F4148", bg2="#072429", ink="#F6E7D2", sub="#E3D8C8", accent="#D08A52", pattern="#1F6168"),
    "parchment": dict(bg1="#EADDC1", bg2="#D3BF95", ink="#3A2414", sub="#5C4029", accent="#8C5A2B", pattern="#C9B386"),
    "slate_silver": dict(bg1="#2B3442", bg2="#141A23", ink="#F1F2F4", sub="#C9CED6", accent="#AEB7C4", pattern="#3E4A5C"),
    # tech / science
    "tech_dark": dict(bg1="#0B1222", bg2="#060A14", ink="#EAF2FF", sub="#A9BEDD", accent="#38BDF8", pattern="#1D3A5F"),
    "tech_purple": dict(bg1="#160D2E", bg2="#0A0618", ink="#F1ECFF", sub="#C4B8EE", accent="#A78BFA", pattern="#33245E"),
    "science_teal": dict(bg1="#063138", bg2="#03191D", ink="#E8FFFB", sub="#A7D8D1", accent="#5EEAD4", pattern="#12545C"),
    "math_ink": dict(bg1="#111A33", bg2="#080D1C", ink="#FFF8E7", sub="#C8CCE0", accent="#FBBF24", pattern="#26345E"),
    # bold
    "orange_black": dict(bg1="#121212", bg2="#121212", ink="#FFFFFF", sub="#CFCFCF", accent="#FF6A3D", shape="#FF6A3D"),
    "yellow_ink": dict(bg1="#FFD23F", bg2="#FFD23F", ink="#111111", sub="#3A3A3A", accent="#D62828", shape="#FFE27A"),
    "blue_yellow": dict(bg1="#1D4ED8", bg2="#1D4ED8", ink="#FFFFFF", sub="#DBE4FF", accent="#FACC15", shape="#2F63F0"),
    "green_lime": dict(bg1="#0F4D33", bg2="#0F4D33", ink="#FFFFFF", sub="#D2EBDD", accent="#B8F34A", shape="#176444"),
    "red_cream": dict(bg1="#B3201F", bg2="#B3201F", ink="#FFF6E5", sub="#FFD9CC", accent="#FFE08A", shape="#C93432"),
    "cream_black": dict(bg1="#F4EFE6", bg2="#F4EFE6", ink="#141414", sub="#4A4A4A", accent="#E85D04", shape="#E9E1D3"),
    # minimal
    "cream_terracotta": dict(bg1="#F3EEE6", bg2="#F3EEE6", ink="#1F1F1F", sub="#555049", accent="#D9643A", shape="#D9643A"),
    "white_blue": dict(bg1="#F6F6F3", bg2="#F6F6F3", ink="#14213D", sub="#4C5670", accent="#2B59C3", shape="#2B59C3"),
    "sand_olive": dict(bg1="#EFE8DC", bg2="#EFE8DC", ink="#2C2A22", sub="#5D5948", accent="#6B7F3A", shape="#8A9A5B"),
    "grey_coral": dict(bg1="#ECECEA", bg2="#ECECEA", ink="#1E1E1E", sub="#55524F", accent="#F0645A", shape="#F0645A"),
    "black_lime": dict(bg1="#161616", bg2="#161616", ink="#F5F5F5", sub="#BDBDBD", accent="#C6F432", shape="#C6F432"),
    # nature
    "sage": dict(bg1="#EEF3E8", bg2="#D7E5CB", ink="#1F3D29", sub="#4B6650", accent="#E39B32", leaves=["#6A9A5B", "#4E7D48", "#8DB580", "#3C6B3E"]),
    "peach": dict(bg1="#FFF3E9", bg2="#FBD9C0", ink="#5A2D18", sub="#7D5340", accent="#E0703A", leaves=["#7AA65E", "#5C8A4A", "#A3C47F", "#E9A06B"]),
    "mint": dict(bg1="#EAF7F2", bg2="#CDEBDF", ink="#12443A", sub="#3E6B60", accent="#F2A541", leaves=["#4FA382", "#2F7F63", "#86C9A9", "#F2C46D"]),
    "kitchen": dict(bg1="#FFF8EC", bg2="#FBE7C6", ink="#7A2E1D", sub="#8F5A40", accent="#E4572E", leaves=["#5B8C3A", "#3F6F2A", "#8DB255", "#E4572E"]),
    # academic: bg1 = top block, bg2 = paper
    "academic_blue": dict(bg1="#1E3A5F", bg2="#F5F3EE", ink="#FFFFFF", sub="#C9D6E8", accent="#E0A526", dark="#1E3A5F", pattern="#2C4C78"),
    "academic_green": dict(bg1="#1F4D3A", bg2="#F4F2EC", ink="#FFFFFF", sub="#CFE3D8", accent="#D9A441", dark="#1F4D3A", pattern="#2D6450"),
    "academic_maroon": dict(bg1="#6B1E2E", bg2="#F6F2EC", ink="#FFFFFF", sub="#F0D2D8", accent="#D4AF37", dark="#6B1E2E", pattern="#84303F"),
    "school_bright": dict(bg1="#2563EB", bg2="#FFFDF7", ink="#FFFFFF", sub="#DCE7FF", accent="#F59E0B", dark="#1E3A8A", pattern="#3B76F5"),
    # kids: bg1 sky top, bg2 sky bottom, ink = title fill
    "kids_day": dict(bg1="#6EC6F5", bg2="#D9F2FF", ink="#FF6B35", sub="#2B2D42", accent="#FFD23F", accent2="#FF4F8B", hills=["#9BD770", "#6CC160", "#3E9A4A"], night=False),
    "kids_sunset": dict(bg1="#FF8E72", bg2="#FFE0A3", ink="#5B2A86", sub="#2B2D42", accent="#FFF1A8", accent2="#00A6A6", hills=["#F2A65A", "#D9775B", "#A8545F"], night=False),
    "kids_night": dict(bg1="#1B1F4B", bg2="#4B4FA8", ink="#FFD23F", sub="#1B1F4B", accent="#FFF4C2", accent2="#FF7AB6", hills=["#3F7D6E", "#2E6155", "#1E463E"], night=True),
    "kids_meadow": dict(bg1="#A8E6CF", bg2="#F6FFF0", ink="#E63946", sub="#2B2D42", accent="#FFD166", accent2="#118AB2", hills=["#B5E48C", "#76C893", "#34A0A4"], night=False),
    # cinematic: bg1 top sky, bg2 horizon
    "thriller": dict(bg1="#04060B", bg2="#1E2D40", ink="#F4F4F4", sub="#C2C9D3", accent="#E63946", glow="#E63946"),
    "mystery": dict(bg1="#060A14", bg2="#2F4566", ink="#F1F5FF", sub="#B9C6DE", accent="#9EC5FF", glow="#9EC5FF"),
    "fantasy": dict(bg1="#0A0F26", bg2="#4A3470", ink="#FFF3D6", sub="#E3D3F2", accent="#F2C14E", glow="#F2C14E"),
    "scifi": dict(bg1="#03030B", bg2="#14315C", ink="#E9FFFD", sub="#A9D6E5", accent="#4FD1C5", glow="#4FD1C5"),
    "romance": dict(bg1="#2D0F33", bg2="#E6858F", ink="#FFF1F3", sub="#FFD6DE", accent="#FFD1DC", glow="#FF9EB5"),
    "horror": dict(bg1="#000000", bg2="#3A0507", ink="#F2E9E4", sub="#C9B8B0", accent="#C1121F", glow="#C1121F"),
    "desert": dict(bg1="#1B0F0A", bg2="#C9773D", ink="#FFF2DC", sub="#F2D8B8", accent="#F5C16C", glow="#F5C16C"),
    "drama": dict(bg1="#0F131D", bg2="#5D6C82", ink="#F4F1EA", sub="#D2D6DE", accent="#E9E3D5", glow="#E9E3D5"),
    "sunrise": dict(bg1="#2B1B3D", bg2="#F29E4C", ink="#FFF8EE", sub="#FCE3C8", accent="#FFD38A", glow="#FFD38A"),
}

# niche: layout, motif, palettes, (arabic title font, latin title font), (arabic small, latin small)
N = {
    "islamic": ("geometric", "islamic_star", ["emerald_gold", "navy_gold", "teal_copper", "burgundy_gold"], ("amiri-bold", "playfair"), ("amiri", "playfair-regular")),
    "history": ("classic", "rosette", ["burgundy_gold", "navy_gold", "parchment", "teal_copper"], ("amiri-bold", "playfair"), ("amiri", "playfair-regular")),
    "heritage": ("classic", "rosette", ["parchment", "emerald_gold", "burgundy_gold"], ("amiri-bold", "playfair"), ("amiri", "playfair-regular")),
    "poetry": ("classic", "none", ["parchment", "navy_gold", "burgundy_gold"], ("ruqaa", "playfair"), ("amiri", "playfair-regular")),
    "literature": ("classic", "rosette", ["parchment", "burgundy_gold", "slate_silver"], ("ruqaa", "playfair"), ("amiri", "playfair-regular")),
    "biography": ("classic", "none", ["slate_silver", "navy_gold", "parchment"], ("amiri-bold", "playfair"), ("readex-medium", "playfair-regular")),
    "law": ("classic", "none", ["navy_gold", "slate_silver", "burgundy_gold"], ("amiri-bold", "playfair"), ("readex-medium", "playfair-regular")),
    "philosophy": ("minimal", "circle", ["sand_olive", "cream_terracotta", "black_lime"], ("amiri-bold", "playfair"), ("readex-medium", "readex-medium")),
    "psychology": ("minimal", "circle", ["grey_coral", "white_blue", "cream_terracotta"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "self-help": ("bold", "circle", ["yellow_ink", "orange_black", "blue_yellow", "cream_black"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "business": ("bold", "circle", ["orange_black", "blue_yellow", "cream_black", "green_lime"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "finance": ("bold", "circle", ["green_lime", "orange_black", "blue_yellow"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "marketing": ("bold", "circle", ["red_cream", "yellow_ink", "orange_black"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "science": ("geometric", "hex", ["science_teal", "tech_dark", "math_ink"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "math": ("geometric", "grid", ["math_ink", "tech_dark", "science_teal"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "technology": ("geometric", "circuit", ["tech_dark", "tech_purple", "science_teal"], ("kufi", "readex"), ("readex-medium", "readex-medium")),
    "programming": ("geometric", "circuit", ["tech_dark", "black_lime", "tech_purple"], ("kufi", "readex"), ("readex-medium", "readex-medium")),
    "health": ("nature", "leaves", ["mint", "sage", "peach"], ("baloo", "playfair"), ("readex-medium", "readex-medium")),
    "nutrition": ("nature", "leaves", ["peach", "sage", "mint"], ("baloo", "playfair"), ("readex-medium", "readex-medium")),
    "cooking": ("nature", "leaves", ["kitchen", "peach", "sage"], ("lalezar", "playfair"), ("readex-medium", "readex-medium")),
    "parenting": ("nature", "leaves", ["peach", "mint", "sage"], ("baloo", "playfair"), ("readex-medium", "readex-medium")),
    "environment": ("nature", "leaves", ["sage", "mint"], ("amiri-bold", "playfair"), ("readex-medium", "readex-medium")),
    "academic": ("academic", "grid", ["academic_blue", "academic_maroon", "academic_green"], ("amiri-bold", "playfair"), ("readex-medium", "readex-medium")),
    "textbook": ("academic", "hex", ["school_bright", "academic_blue", "academic_green"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "language": ("academic", "grid", ["school_bright", "academic_maroon", "academic_green"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "children-story": ("kids", "scene", ["kids_day", "kids_sunset", "kids_night", "kids_meadow"], ("baloo", "baloo"), ("baloo-medium", "baloo-medium")),
    "children-education": ("kids", "scene", ["kids_meadow", "kids_day", "kids_sunset"], ("baloo", "baloo"), ("baloo-medium", "baloo-medium")),
    "novel-thriller": ("cinematic", "city", ["thriller", "mystery", "horror"], ("lalezar", "playfair"), ("readex-medium", "readex-medium")),
    "novel-mystery": ("cinematic", "city", ["mystery", "thriller", "drama"], ("amiri-bold", "playfair"), ("readex-medium", "readex-medium")),
    "novel-fantasy": ("cinematic", "mountains", ["fantasy", "sunrise", "mystery"], ("ruqaa", "playfair"), ("amiri", "playfair-regular")),
    "novel-scifi": ("cinematic", "planet", ["scifi", "tech_purple", "mystery"], ("kufi", "readex"), ("readex-medium", "readex-medium")),
    "novel-romance": ("cinematic", "sea", ["romance", "sunrise", "drama"], ("ruqaa", "playfair"), ("amiri", "playfair-regular")),
    "novel-horror": ("cinematic", "forest", ["horror", "thriller", "mystery"], ("lalezar", "playfair"), ("readex-medium", "readex-medium")),
    "novel-historical": ("cinematic", "desert", ["desert", "sunrise", "drama"], ("amiri-bold", "playfair"), ("amiri", "playfair-regular")),
    "novel-drama": ("cinematic", "mountains", ["drama", "sunrise", "romance"], ("amiri-bold", "playfair"), ("amiri", "playfair-regular")),
    "travel": ("cinematic", "mountains", ["sunrise", "desert", "drama"], ("readex", "playfair"), ("readex-medium", "readex-medium")),
    "guide": ("minimal", "block", ["white_blue", "cream_terracotta", "grey_coral", "sand_olive"], ("readex", "readex"), ("readex-medium", "readex-medium")),
    "general": ("minimal", "circle", ["cream_terracotta", "white_blue", "sand_olive", "grey_coral"], ("readex", "readex"), ("readex-medium", "readex-medium")),
}
for _p in [p for niche in N.values() for p in niche[2]]:
    assert _p in P, _p

ALIASES = {
    "islamic": ["islam", "religion", "religious", "quran", "hadith", "fiqh", "seerah", "اسلام", "إسلام", "ديني", "دين", "قرآن", "قران", "حديث", "فقه", "سيرة", "عقيدة", "تفسير", "religieux"],
    "history": ["تاريخ", "histoire", "historique", "civilization", "حضارة"],
    "heritage": ["تراث", "patrimoine"],
    "poetry": ["poem", "شعر", "ديوان", "poésie", "poesie"],
    "literature": ["أدب", "ادب", "littérature", "essays", "مقالات"],
    "biography": ["سيرة ذاتية", "تراجم", "biographie", "memoir", "مذكرات"],
    "law": ["قانون", "droit", "legal", "politics", "سياسة"],
    "philosophy": ["فلسفة", "philosophie"],
    "psychology": ["علم النفس", "نفس", "psychologie"],
    "self-help": ["self help", "تطوير الذات", "تنمية بشرية", "تحفيز", "motivation", "développement personnel", "productivity", "إنتاجية"],
    "business": ["أعمال", "ريادة", "entrepreneur", "management", "إدارة", "affaires"],
    "finance": ["مال", "استثمار", "money", "invest", "finances"],
    "marketing": ["تسويق", "sales", "مبيعات"],
    "science": ["علوم", "علم", "physics", "chemistry", "biology", "فيزياء", "كيمياء", "أحياء", "sciences"],
    "math": ["رياضيات", "mathématiques", "maths", "mathematics"],
    "technology": ["تقنية", "تكنولوجيا", "ذكاء اصطناعي", "ai", "technologie", "tech"],
    "programming": ["برمجة", "code", "coding", "programmation", "developer"],
    "health": ["صحة", "طب", "wellness", "santé", "fitness", "رياضة"],
    "nutrition": ["تغذية", "diet", "حمية"],
    "cooking": ["طبخ", "وصفات", "مطبخ", "cuisine", "recipes", "cookbook"],
    "parenting": ["تربية", "أسرة", "parentalité", "family"],
    "environment": ["بيئة", "nature", "طبيعة", "gardening", "زراعة"],
    "academic": ["أكاديمي", "اكاديمي", "بحث", "research", "university", "جامعي", "académique", "thesis"],
    "textbook": ["مدرسي", "دراسي", "scolaire", "school", "manuel"],
    "language": ["لغة", "تعلم اللغة", "langue", "grammar", "نحو", "vocabulary"],
    "children-story": ["children", "kids", "أطفال", "اطفال", "طفل", "قصة أطفال", "enfants", "conte"],
    "children-education": ["تعليمي للأطفال", "kids education", "éducatif"],
    "novel-thriller": ["thriller", "إثارة", "تشويق", "action"],
    "novel-mystery": ["mystery", "بوليسي", "بوليسية", "جريمة", "policier", "crime", "detective"],
    "novel-fantasy": ["fantasy", "خيال", "فانتازيا", "fantastique"],
    "novel-scifi": ["sci-fi", "science fiction", "خيال علمي", "space", "فضاء"],
    "novel-romance": ["romance", "رومانسية", "حب", "romantique", "love"],
    "novel-horror": ["horror", "رعب", "horreur"],
    "novel-historical": ["historical novel", "رواية تاريخية", "roman historique"],
    "novel-drama": ["novel", "رواية", "roman", "drama", "دراما", "اجتماعية"],
    "travel": ["سفر", "رحلة", "رحلات", "voyage", "geography", "جغرافيا"],
    "guide": ["دليل", "how to", "how-to", "manual", "guide", "كيف", "خطوات"],
}


def resolve_niche(value: str | None) -> str:
    v = (value or "").strip().lower()
    if not v:
        return "general"
    if v in N:
        return v
    v2 = v.replace("_", "-").replace(" ", "-")
    if v2 in N:
        return v2
    for key, words in ALIASES.items():
        for w in sorted(words, key=len, reverse=True):
            if w in v:
                return key
    return "general"


LABELS = {
    "ar": dict(book="الكتاب {n}", part="الجزء {n}", age="{a} سنوات", ages_all="لكل الأعمار", series="سلسلة"),
    "en": dict(book="Book {n}", part="Book {n}", age="Ages {a}", ages_all="All ages", series="Series"),
    "fr": dict(book="Tome {n}", part="Tome {n}", age="{a} ans", ages_all="Tous âges", series="Série"),
    "es": dict(book="Libro {n}", part="Libro {n}", age="{a} años", ages_all="Todas las edades", series="Serie"),
    "de": dict(book="Band {n}", part="Band {n}", age="{a} Jahre", ages_all="Alle Altersstufen", series="Reihe"),
    "tr": dict(book="{n}. Kitap", part="{n}. Kitap", age="{a} yaş", ages_all="Her yaş", series="Seri"),
}


def L(lang: str) -> dict:
    return LABELS.get(ts.lang_base(lang), LABELS["en"])


# ------------------------------------------------------------------ helpers (Pillow)

def rgb(h: str, a: int | None = None):
    h = h.lstrip("#")
    c = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return c + (a,) if a is not None else c


def mix(c1: str, c2: str, t: float) -> str:
    a, b = rgb(c1), rgb(c2)
    return "#%02X%02X%02X" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def luminance(h: str) -> float:
    r, g, b = (v / 255 for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


class ScaledDraw:
    """ImageDraw that takes logical cover coordinates (1600 px wide) and draws `s` times larger.

    Text is measured with logical-size fonts (so layouts stay the same at any resolution) and
    drawn with the same face at s times the size."""

    def __init__(self, draw, s: float = 1.0):
        self._d, self.s = draw, s

    def _p(self, v):
        if isinstance(v, (int, float)):
            return v * self.s
        if isinstance(v, (list, tuple)):
            return type(v)(self._p(x) for x in v)
        return v

    def _kw(self, kw):
        if kw.get("width"):
            kw["width"] = max(1, round(kw["width"] * self.s))
        if kw.get("stroke_width"):
            kw["stroke_width"] = max(1, round(kw["stroke_width"] * self.s))
        return kw

    def line(self, xy, **kw):
        self._d.line(self._p(xy), **self._kw(kw))

    def rectangle(self, xy, **kw):
        self._d.rectangle(self._p(xy), **self._kw(kw))

    def rounded_rectangle(self, xy, radius=0, **kw):
        self._d.rounded_rectangle(self._p(xy), radius * self.s, **self._kw(kw))

    def ellipse(self, xy, **kw):
        self._d.ellipse(self._p(xy), **self._kw(kw))

    def polygon(self, xy, **kw):
        self._d.polygon(self._p(xy), **self._kw(kw))

    def regular_polygon(self, bounding_circle, n_sides, rotation=0, **kw):
        self._d.regular_polygon(self._p(bounding_circle), n_sides, rotation, **self._kw(kw))

    def pieslice(self, xy, start, end, **kw):
        self._d.pieslice(self._p(xy), start, end, **self._kw(kw))

    def arc(self, xy, start, end, **kw):
        self._d.arc(self._p(xy), start, end, **self._kw(kw))

    def text(self, xy, text, font=None, **kw):
        self._d.text(self._p(xy), text, font=ts.scaled_font(font, self.s), **self._kw(kw))

    def textlength(self, text, font=None, **kw):
        return self._d.textlength(text, font=font, **kw)

    def textbbox(self, xy, text, font=None, **kw):
        return self._d.textbbox(xy, text, font=font, **kw)


class Cover:
    def __init__(self, a, niche: str, palette: str, seed: int, scale: float = 1.0, bleed: int = 0):
        """scale: output pixels per logical pixel. bleed: logical px of print bleed around the canvas
        (decorations that would sit near a trim line are moved inwards)."""
        from PIL import Image, ImageDraw  # noqa: F401
        self.s, self.bleed = scale, bleed
        self.PW, self.PH = round(W * scale), round(H * scale)
        self.a, self.niche, self.pname, self.p = a, niche, palette, P[palette]
        self.layout, self.motif, _, self.title_fonts, self.small_fonts = N[niche]
        if a.layout:
            self.layout = a.layout
        self.rng = random.Random(seed)
        self.lang = a.lang or ts.guess_lang(a.title)
        self.rtl = ts.is_rtl_lang(self.lang)
        self.labels = L(self.lang)
        self.img = Image.new("RGBA", (self.PW, self.PH), rgb(self.p["bg1"], 255))
        self.m = 120  # side margin for text

    # --- primitives
    def layer(self):
        from PIL import Image
        return Image.new("RGBA", (self.PW, self.PH), (0, 0, 0, 0))

    def px(self, box):
        """Logical box -> output pixel box."""
        return tuple(round(v * self.s) for v in box)

    def fill(self, color, box):
        self.img.paste(color, self.px(box))

    def put(self, layer, blur: float = 0):
        from PIL import ImageFilter
        if blur:
            layer = layer.filter(ImageFilter.GaussianBlur(blur * self.s))
        self.img.alpha_composite(layer)

    def gradient(self, c1, c2, box=(0, 0, W, H), horizontal=False):
        from PIL import Image
        x0, y0, x1, y1 = self.px(box)
        size = (x1 - x0, y1 - y0)
        mask = Image.linear_gradient("L")
        if horizontal:
            mask = mask.rotate(90)
        mask = mask.resize(size)
        top = Image.new("RGBA", size, rgb(c1, 255))
        bot = Image.new("RGBA", size, rgb(c2, 255))
        self.img.paste(Image.composite(bot, top, mask), (x0, y0))

    def glow(self, cx, cy, r, color, strength=0.6):
        from PIL import Image
        r = int(r * self.s)
        cx, cy = cx * self.s, cy * self.s
        mask = Image.radial_gradient("L").resize((2 * r, 2 * r))
        mask = mask.point(lambda v: int(max(0, 255 - v) * strength))
        lay = self.layer()
        blob = Image.new("RGBA", (2 * r, 2 * r), rgb(color, 255))
        blob.putalpha(mask)
        lay.paste(blob, (int(cx - r), int(cy - r)), blob)
        self.img.alpha_composite(lay)

    def grain(self, amount=0.06):
        from PIL import Image, ImageChops
        noise = Image.effect_noise((W, H), 48)
        if self.s != 1:
            noise = noise.resize((self.PW, self.PH), Image.BICUBIC)
        noise = noise.convert("RGBA")
        base = self.img.convert("RGB")
        grained = ImageChops.add(base, noise.convert("RGB"), 1.0, -128)
        self.img = Image.blend(base, grained, amount).convert("RGBA")

    def vignette(self, strength=0.4):
        from PIL import Image
        pw, ph = self.PW, self.PH
        big = Image.radial_gradient("L").resize((int(pw * 1.5), int(ph * 1.3)))
        mask = big.crop(((big.width - pw) // 2, (big.height - ph) // 2, (big.width - pw) // 2 + pw, (big.height - ph) // 2 + ph))
        mask = mask.point(lambda v: int(max(0, v - 120) * 1.9 * strength))
        dark = Image.new("RGBA", (pw, ph), (0, 0, 0, 255))
        dark.putalpha(mask)
        self.img.alpha_composite(dark)

    def draw(self, layer=None):
        from PIL import ImageDraw
        return ScaledDraw(ImageDraw.Draw(layer if layer is not None else self.img, "RGBA"), self.s)

    # --- text
    def font_for(self, text: str, role: str) -> str:
        pair = self.title_fonts if role == "title" else self.small_fonts
        name = pair[0] if ts.has_arabic(text) else pair[1]
        return ts.resolve_font_name(name, text)

    def x_for(self, align: str, margin: int | None = None) -> tuple[int, str]:
        m = self.m if margin is None else margin
        if align == "center":
            return W // 2, "ma"
        start_right = self.rtl
        if align == "end":
            start_right = not start_right
        return (W - m, "ra") if start_right else (m, "la")

    def text_block(self, text, role, box_w, max_h, max_lines, size, y, align="center", fill="#FFFFFF",
                   margin=None, gap=1.18, shadow=None, glow=None, stroke=0, stroke_fill=None, measure_only=False):
        """Draw wrapped, fitted text. Returns the y under the block."""
        if not text:
            return y
        d = self.draw()
        font, lines, lh = ts.fit_text(d, text, self.font_for(text, role), box_w, max_h, max_lines, size, line_gap=gap)
        bottom = y + ts.block_height(font, len(lines), lh)
        if measure_only:
            return bottom
        x, anchor = self.x_for(align, margin)
        for effect, offset in ((glow, (0, 0)), (shadow, (0, 10))):
            if not effect:
                continue
            color, blur = effect
            lay = self.layer()
            ld = self.draw(lay)
            for i, ln in enumerate(lines):
                ts.draw_text(ld, (x + offset[0], y + offset[1] + i * lh), ln, font, rgb(color, 230), anchor=anchor,
                             stroke_width=stroke, stroke_fill=rgb(color, 230))
            self.put(lay, blur)
        for i, ln in enumerate(lines):
            kw = {"stroke_width": stroke, "stroke_fill": rgb(stroke_fill)} if stroke else {}
            ts.draw_text(d, (x, y + i * lh), ln, font, rgb(fill), anchor=anchor, **kw)
        return bottom

    def small(self, text, y, fill, size=58, align="center", spaced=False, margin=None, role="small"):
        if not text:
            return y
        if spaced and not ts.has_rtl(text):
            return self.tracked(text.upper(), y, fill, size, align, margin, role)
        return self.text_block(text, role, W - 2 * (margin or self.m), size * 2.6, 2, size, y, align, fill, margin=margin)

    def tracked(self, text, y, fill, size, align, margin=None, role="small", tracking=0.22):
        """Letter-spaced line (Latin only: spacing would break Arabic joining)."""
        d = self.draw()
        m = self.m if margin is None else margin
        while True:
            font = ts.load_font(self.font_for(text, role), size)
            widths = [d.textlength(ch, font=font) for ch in text]
            track = size * tracking
            total = sum(widths) + track * (len(text) - 1)
            if total <= W - 2 * m or size < 20:
                break
            size = int(size * 0.92)
        x, anchor = self.x_for(align, margin)
        x0 = x - total / 2 if anchor[0] == "m" else (x - total if anchor[0] == "r" else x)
        for ch, w in zip(text, widths):
            d.text((x0, y), ch, font=font, fill=rgb(fill), anchor="la")
            x0 += w + track
        asc, desc = font.getmetrics()
        return y + asc + desc

    # --- series / age
    def series_line(self) -> str:
        a = self.a
        parts = []
        if a.series:
            parts.append(a.series)
        if a.number:
            parts.append(self.labels["part"].format(n=a.number))
        return "  ·  ".join(parts)

    def age_text(self) -> str:
        a = self.a
        if not a.age:
            return ""
        if a.age.strip().lower() in {"all", "الجميع", "للجميع", "tous"}:
            return self.labels["ages_all"]
        return self.labels["age"].format(a=a.age.strip())

    # --- motifs
    def star8(self, d, cx, cy, r, color, width=3, fill=None):
        pts = []
        for k in range(16):
            ang = math.radians(k * 22.5 - 90)
            rr = r if k % 2 == 0 else r * 0.7654
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        d.polygon(pts, outline=color, width=width, fill=fill)

    def star5(self, d, cx, cy, r, color):
        pts = []
        for k in range(10):
            ang = math.radians(k * 36 - 90)
            rr = r if k % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        d.polygon(pts, fill=color)

    def pattern(self, motif, color, alpha=70, fade_band=None):
        """Tiled pattern on its own layer; fade_band=(y0, y1) is kept clear for text."""
        from PIL import Image
        lay = self.layer()
        d = self.draw(lay)
        c = rgb(color, alpha)
        rng = self.rng
        if motif == "islamic_star":
            s = 230
            for j in range(-1, H // s + 2):
                for i in range(-1, W // s + 2):
                    cx, cy = i * s + (s // 2 if j % 2 else 0), j * s * 0.86
                    self.star8(d, cx, cy, s * 0.36, c, 3)
                    d.ellipse((cx - s * 0.12, cy - s * 0.12, cx + s * 0.12, cy + s * 0.12), outline=c, width=2)
            for j in range(-1, H // s + 2):
                for i in range(-1, W // s + 2):
                    cx, cy = i * s + (0 if j % 2 else s // 2), j * s * 0.86
                    d.regular_polygon((cx, cy, s * 0.14), 4, rotation=45, outline=c, width=2)
        elif motif == "hex":
            r = 90
            hh = math.sqrt(3) * r
            for i in range(-1, int(W / (1.5 * r)) + 2):
                for j in range(-1, int(H / hh) + 2):
                    cx, cy = i * 1.5 * r, j * hh + (hh / 2 if i % 2 else 0)
                    d.regular_polygon((cx, cy, r), 6, outline=c, width=2)
                    if rng.random() < 0.18:
                        d.regular_polygon((cx, cy, r * 0.94), 6, fill=rgb(color, alpha // 3))
                    if rng.random() < 0.25:
                        vx, vy = cx + r, cy
                        d.ellipse((vx - 9, vy - 9, vx + 9, vy + 9), fill=rgb(color, min(255, alpha * 2)))
        elif motif == "circuit":
            g = 40
            for _ in range(70):
                x, y = rng.randrange(0, W // g) * g, rng.randrange(0, H // g) * g
                pts = [(x, y)]
                dx, dy = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
                for _ in range(rng.randint(3, 9)):
                    step = rng.randint(2, 7) * g
                    x, y = x + dx * step, y + dy * step
                    pts.append((x, y))
                    if rng.random() < 0.5:
                        dx, dy = (dy, dx) if rng.random() < 0.5 else (-dy, -dx)
                d.line(pts, fill=c, width=4, joint="curve")
                ex, ey = pts[-1]
                d.ellipse((ex - 11, ey - 11, ex + 11, ey + 11), outline=c, width=4)
                sx, sy = pts[0]
                d.ellipse((sx - 7, sy - 7, sx + 7, sy + 7), fill=c)
        elif motif == "grid":
            g = 64
            for x in range(0, W + g, g):
                d.line([(x, 0), (x, H)], fill=rgb(color, alpha // 2), width=1)
            for y in range(0, H + g, g):
                d.line([(0, y), (W, y)], fill=rgb(color, alpha // 2), width=1)
            for x in range(0, W + g, g * 4):
                d.line([(x, 0), (x, H)], fill=c, width=2)
            for y in range(0, H + g, g * 4):
                d.line([(0, y), (W, y)], fill=c, width=2)
        elif motif == "dots":
            g = 44
            for x in range(g // 2, W, g):
                for y in range(g // 2, H, g):
                    d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=c)
        if fade_band:
            y0, y1 = fade_band
            from PIL import ImageDraw
            mask = Image.new("L", (self.PW, self.PH), 255)
            md = ScaledDraw(ImageDraw.Draw(mask), self.s)
            md.rectangle((0, y0, W, y1), fill=0)
            from PIL import ImageFilter
            mask = mask.filter(ImageFilter.GaussianBlur(120 * self.s))
            alpha_ch = lay.getchannel("A")
            from PIL import ImageChops
            lay.putalpha(ImageChops.multiply(alpha_ch, mask))
        self.put(lay)

    def ornament_divider(self, cy, width, color, align="center"):
        d = self.draw()
        if align == "center":
            cx = W // 2
        else:
            cx = (W - self.m - width // 2) if self.rtl else (self.m + width // 2)
        d.line([(cx - width // 2, cy), (cx - 26, cy)], fill=rgb(color), width=3)
        d.line([(cx + 26, cy), (cx + width // 2, cy)], fill=rgb(color), width=3)
        d.regular_polygon((cx, cy, 15), 4, rotation=45, fill=rgb(color))
        for sx in (cx - width // 2, cx + width // 2):
            d.ellipse((sx - 6, cy - 6, sx + 6, cy + 6), fill=rgb(color))

    # --- art
    def apply_art(self, path):
        from PIL import Image, ImageOps
        art = Image.open(path).convert("RGBA")
        art = ImageOps.fit(art, (self.PW, self.PH), Image.LANCZOS)
        self.img = art

    # ============================================================== layouts
    def classic(self):
        p, a = self.p, self.a
        light = luminance(p["bg1"]) > 0.5
        if not a.art:
            self.gradient(p["bg1"], p["bg2"])
            self.glow(W / 2, H * 0.45, W * 0.9, mix(p["bg1"], "#FFFFFF", 0.25), 0.35 if not light else 0.5)
            if self.motif == "rosette":
                self.pattern("islamic_star", p["pattern"], 26 if not light else 60)
            self.grain(0.07)
            self.vignette(0.25 if light else 0.45)
        else:
            self.apply_art(a.art)
            self.shade(0.55)
        d = self.draw()
        acc = rgb(p["accent"])
        m1, m2 = 64 + 2 * self.bleed, 96 + 2 * self.bleed  # print: keep the frame clear of the trim line
        d.rectangle((m1, m1, W - m1, H - m1), outline=acc, width=5)
        d.rectangle((m2, m2, W - m2, H - m2), outline=acc, width=2)
        for cx, cy in ((m2, m2), (W - m2, m2), (m2, H - m2), (W - m2, H - m2)):
            d.regular_polygon((cx, cy, 26), 4, rotation=45, fill=acc)
            d.regular_polygon((cx, cy, 12), 4, rotation=45, fill=rgb(p["bg1"]))
        y = 250
        sl = self.series_line()
        if sl:
            y = self.small(sl, y, p["accent"], 54, spaced=True) + 30
            self.ornament_divider(y, 260, p["accent"])
        if self.motif != "none" and not a.art:
            cy = H * 0.27
            self.star8(d, W / 2, cy, 150, acc, 4)
            self.star8(d, W / 2, cy, 104, acc, 2)
            d.ellipse((W / 2 - 40, cy - 40, W / 2 + 40, cy + 40), outline=acc, width=3)
        title_top = int(H * 0.39)
        bottom = self.text_block(a.title, "title", W - 2 * 220, H * 0.30, 4, 190, title_top, "center", p["ink"],
                                 shadow=("#000000", 18) if not light else None)
        self.ornament_divider(bottom + 60, 560, p["accent"])
        y = bottom + 130
        y = self.text_block(a.subtitle, "small", W - 2 * 260, 300, 3, 72, y, "center", p["sub"])
        if a.author:
            self.text_block(a.author, "small", W - 2 * 240, 180, 2, 80, H - 330, "center", p["accent"])
        if a.publisher:
            self.small(a.publisher, H - 210, p["sub"], 40, spaced=True)

    def shade(self, strength=0.6, top=True, bottom=True):
        """Darken top and bottom of an illustration so type stays readable."""
        from PIL import Image
        pw, ph = self.PW, self.PH
        g = Image.linear_gradient("L").resize((pw, ph // 2))
        if top:
            m = g.rotate(180).point(lambda v: int(v * strength))
            dark = Image.new("RGBA", (pw, ph // 2), (0, 0, 0, 255))
            dark.putalpha(m)
            lay = self.layer()
            lay.paste(dark, (0, 0))
            self.img.alpha_composite(lay)
        if bottom:
            m = g.resize((pw, ph - ph // 2)).point(lambda v: int(v * strength))
            dark = Image.new("RGBA", (pw, ph - ph // 2), (0, 0, 0, 255))
            dark.putalpha(m)
            lay = self.layer()
            lay.paste(dark, (0, ph // 2))
            self.img.alpha_composite(lay)

    def geometric(self):
        p, a = self.p, self.a
        x0, x1 = 110, W - 110
        inner_w = x1 - x0 - 2 * 110
        th = self.text_block(a.title, "title", inner_w, H * 0.26, 4, 180, 0, measure_only=True)
        sh = self.text_block(a.subtitle, "small", inner_w, 260, 3, 66, 0, measure_only=True) if a.subtitle else 0
        panel_h = max(int(H * 0.30), th + sh + 330)
        panel_top = int(H * 0.47 - panel_h / 2)
        panel_bot = panel_top + panel_h
        if a.art:
            self.apply_art(a.art)
            self.shade(0.5)
        else:
            self.gradient(p["bg1"], p["bg2"])
            self.glow(W * 0.5, H * 0.5, W * 0.85, p["pattern"], 0.35)
            self.pattern(self.motif, p["pattern"], 120, fade_band=(panel_top - 60, panel_bot + 60))
            self.grain(0.05)
            self.vignette(0.35)
        d = self.draw()
        acc = rgb(p["accent"])
        fill = rgb(p["bg2"], 235)
        if self.motif == "islamic_star":
            ry = 300
            d.rectangle((x0, panel_top, x1, panel_bot), fill=fill)
            d.pieslice((x0, panel_top - ry, x1, panel_top + ry), 180, 360, fill=fill)
            d.arc((x0 + 22, panel_top - ry + 22, x1 - 22, panel_top + ry - 22), 180, 360, fill=acc, width=4)
            d.line([(x0 + 22, panel_top), (x0 + 22, panel_bot - 22), (x1 - 22, panel_bot - 22), (x1 - 22, panel_top)], fill=acc, width=4)
            self.star8(d, W / 2, panel_top - ry + 130, 50, acc, 3)
            self.star8(d, W / 2, panel_top - ry + 130, 30, acc, 2)
            ty = panel_top + 40
            panel_top -= ry
        else:
            d.rounded_rectangle((x0, panel_top, x1, panel_bot), 36, fill=fill, outline=acc, width=4)
            d.rectangle((W / 2 - 90, panel_top - 8, W / 2 + 90, panel_top + 8), fill=acc)
            ty = panel_top + 130
        y = self.text_block(a.title, "title", inner_w, H * 0.26, 4, 180, ty, "center", p["ink"])
        if a.subtitle:
            self.ornament_divider(y + 50, 380, p["accent"])
            self.text_block(a.subtitle, "small", inner_w, 260, 3, 66, y + 110, "center", p["sub"])
        sl = self.series_line()
        if sl:
            self.small(sl, max(170, panel_top - 230), p["accent"], 56, spaced=True)
        if a.author:
            self.text_block(a.author, "small", W - 2 * 200, 170, 2, 78, min(H - 300, panel_bot + 170), "center", p["ink"])
        if a.publisher:
            self.small(a.publisher, H - 170, p["sub"], 40, spaced=True)

    def bold(self):
        p, a = self.p, self.a
        rng = self.rng
        if a.art:
            self.apply_art(a.art)
            self.shade(0.6, top=False)
        else:
            self.fill(rgb(p["bg1"], 255), (0, 0, W, H))
            d = self.draw()
            end_x = 0 if self.rtl else W
            r = int(W * 0.62)
            cy = int(H * 0.16)
            d.ellipse((end_x - r, cy - r, end_x + r, cy + r), fill=rgb(p["shape"], 255 if p["shape"] != p["accent"] else 255))
            d.ellipse((end_x - r - 70, cy - r - 70, end_x + r + 70, cy + r + 70), outline=rgb(p["accent"]), width=6)
            sx = W - 340 if self.rtl else 120
            for i in range(6):
                for j in range(6):
                    x, y = sx + i * 40, 260 + j * 40
                    d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=rgb(p["accent"]))
            if rng.random() < 0.5:
                self.grain(0.04)
        d = self.draw()
        acc = rgb(p["accent"])
        sl = self.series_line()
        if sl:
            self.small(sl, 150, p["ink"] if a.art else p["sub"], 50, align="start", spaced=True)
        bar_x = (W - self.m - 240) if self.rtl else self.m
        top = int(H * 0.42)
        d.rectangle((bar_x, top - 70, bar_x + 240, top - 46), fill=acc)
        font_name = self.font_for(a.title, "title")
        font, lines, lh = ts.fit_text(d, a.title, font_name, W - 2 * self.m, H * 0.36, 5, 250, line_gap=1.04)
        x, anchor = self.x_for("start")
        for i, ln in enumerate(lines):
            color = p["accent"] if (i == len(lines) - 1 and len(lines) > 1) else p["ink"]
            ts.draw_text(d, (x, top + i * lh), ln, font, rgb(color), anchor=anchor)
        y = top + ts.block_height(font, len(lines), lh) + 40
        y = self.text_block(a.subtitle, "small", W - 2 * self.m - 200, 280, 3, 70, y, "start", p["sub"])
        if a.author:
            ly = H - 300
            d.line([(self.m, ly), (W - self.m, ly)], fill=rgb(p["sub"]), width=2)
            self.small(a.author, ly + 50, p["ink"], 70, align="start", spaced=True)
        if a.publisher:
            self.small(a.publisher, H - 140, p["sub"], 38, align="end", spaced=True)

    def kids(self):
        p, a = self.p, self.a
        rng = self.rng
        if a.art:
            self.apply_art(a.art)
            self.shade(0.35, bottom=False)
        else:
            self.gradient(p["bg1"], p["bg2"])
            d = self.draw()
            if p["night"]:
                for _ in range(140):
                    x, y = rng.uniform(0, W), rng.uniform(0, H * 0.7)
                    s = rng.choice([2, 2, 3, 4])
                    d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 240, rng.randint(120, 255)))
                for _ in range(10):
                    self.star5(d, rng.uniform(80, W - 80), rng.uniform(100, H * 0.62), rng.uniform(16, 30), rgb(p["accent"], 230))
                mx, my = (W * 0.22, H * 0.47) if not self.rtl else (W * 0.78, H * 0.47)
                self.glow(mx, my, 330, p["accent"], 0.5)
                d.ellipse((mx - 150, my - 150, mx + 150, my + 150), fill=rgb(p["accent"]))
                d.ellipse((mx - 80, my - 190, mx + 220, my + 110), fill=rgb(mix(p["bg1"], p["bg2"], 0.45)))
            else:
                sx, sy = (W * 0.80, H * 0.50) if not self.rtl else (W * 0.20, H * 0.50)
                self.glow(sx, sy, 380, p["accent"], 0.55)
                for k in range(12):
                    ang = math.radians(k * 30 + 8)
                    r1, r2 = 175, 260
                    pts = [(sx + r1 * math.cos(ang - 0.11), sy + r1 * math.sin(ang - 0.11)),
                           (sx + r2 * math.cos(ang), sy + r2 * math.sin(ang)),
                           (sx + r1 * math.cos(ang + 0.11), sy + r1 * math.sin(ang + 0.11))]
                    d.polygon(pts, fill=rgb(p["accent"]))
                d.ellipse((sx - 150, sy - 150, sx + 150, sy + 150), fill=rgb(p["accent"]))
                for cx, cy, s in ((W * 0.18, H * 0.43, 1.0), (W * 0.62, H * 0.38, 0.75), (W * 0.40, H * 0.56, 0.6)):
                    self.cloud(cx, cy, s)
                for _ in range(26):
                    x, y = rng.uniform(60, W - 60), rng.uniform(H * 0.36, H * 0.66)
                    col = rng.choice([p["accent2"], p["ink"], "#FFFFFF", p["accent"]])
                    if rng.random() < 0.5:
                        self.star5(d, x, y, rng.uniform(9, 18), rgb(col, 220))
                    else:
                        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=rgb(col, 200))
            hills = p["hills"]
            d = self.draw()
            d.ellipse((-W * 0.6, H * 0.70, W * 0.9, H * 1.25), fill=rgb(hills[0]))
            d.ellipse((W * 0.25, H * 0.73, W * 1.7, H * 1.3), fill=rgb(hills[1]))
            d.ellipse((-W * 0.3, H * 0.84, W * 1.3, H * 1.45), fill=rgb(hills[2]))
            for _ in range(18):
                x, y = rng.uniform(40, W - 40), rng.uniform(H * 0.86, H * 0.97)
                c = rng.choice(["#FFFFFF", p["accent"], p["accent2"]])
                for k in range(5):
                    ang = math.radians(k * 72)
                    d.ellipse((x + 14 * math.cos(ang) - 9, y + 14 * math.sin(ang) - 9, x + 14 * math.cos(ang) + 9, y + 14 * math.sin(ang) + 9), fill=rgb(c))
                d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=rgb("#FFB703"))
        y = 260
        sl = self.series_line()
        if sl:
            y = self.pill(sl, y - 90, "#FFFFFF", p["sub"], 50) + 40
        y = self.text_block(a.title, "title", W - 2 * 150, H * 0.27, 3, 230, y, "center", p["ink"],
                            stroke=16, stroke_fill="#FFFFFF", shadow=("#000000", 16), gap=1.12)
        if a.subtitle:
            self.pill(a.subtitle, y + 40, "#FFFFFF", p["sub"], 58)
        age = self.age_text()
        if age:
            bx, by, r = ((W - 190) if self.rtl else 190), H * 0.64, 125
            d = self.draw()
            d.ellipse((bx - r - 10, by - r - 10, bx + r + 10, by + r + 10), fill=rgb("#FFFFFF"))
            d.ellipse((bx - r, by - r, bx + r, by + r), fill=rgb(p["accent2"]))
            f = ts.load_font(self.font_for(age, "small"), 64 if len(age) < 9 else 50)
            lines = ts.wrap_words(d, age, f, 2 * r - 40)
            lh = int(f.size * 1.1)
            for i, ln in enumerate(lines):
                ts.draw_text(d, (bx, by - lh * len(lines) / 2 + i * lh + lh / 2), ln, f, rgb("#FFFFFF"), anchor="mm")
        if a.author:
            self.pill(a.author, H - 250, "#FFFFFF", p["sub"], 60)

    def cloud(self, cx, cy, s):
        lay = self.layer()
        d = self.draw(lay)
        for dx, dy, r in ((0, 0, 110), (-120, 30, 80), (120, 30, 85), (-60, -50, 85), (60, -40, 95), (0, 45, 90)):
            r *= s
            d.ellipse((cx + dx * s - r, cy + dy * s - r, cx + dx * s + r, cy + dy * s + r), fill=(255, 255, 255, 240))
        sh = self.layer()
        sd = self.draw(sh)
        sd.ellipse((cx - 200 * s, cy + 70 * s, cx + 200 * s, cy + 130 * s), fill=(0, 0, 0, 40))
        self.put(sh, 24)
        self.put(lay)

    def pill(self, text, y, bg, fg, size):
        d = self.draw()
        font = ts.load_font(self.font_for(text, "small"), size)
        lines = ts.wrap_balanced(d, text, font, W - 2 * 220)
        lh = int(size * 1.25)
        wmax = max(ts.text_width(d, ln, font) for ln in lines)
        pad_x, pad_y = 56, 26
        box = (W / 2 - wmax / 2 - pad_x, y, W / 2 + wmax / 2 + pad_x, y + lh * len(lines) + 2 * pad_y)
        sh = self.layer()
        self.draw(sh).rounded_rectangle((box[0], box[1] + 10, box[2], box[3] + 10), 60, fill=(0, 0, 0, 70))
        self.put(sh, 12)
        d.rounded_rectangle(box, 60, fill=rgb(bg))
        for i, ln in enumerate(lines):
            ts.draw_text(d, (W / 2, y + pad_y + i * lh + lh * 0.12), ln, font, rgb(fg), anchor="ma")
        return box[3]

    def cinematic(self):
        p, a = self.p, self.a
        rng = self.rng
        if a.art:
            self.apply_art(a.art)
            self.shade(0.7)
        else:
            self.gradient(p["bg1"], p["bg2"], (0, 0, W, int(H * 0.72)))
            self.fill(rgb(p["bg2"], 255), (0, int(H * 0.72), W, H))
            d = self.draw()
            if self.motif in ("mountains", "planet", "forest", "city", "desert") and self.pname not in ("romance", "sunrise"):
                for _ in range(260):
                    x, y = rng.uniform(0, W), rng.uniform(0, H * 0.6)
                    s = rng.choice([1, 1, 2, 2, 3])
                    d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 255, rng.randint(60, 230)))
            hx, hy = W * (0.32 if self.rtl else 0.68), H * (0.27 if self.motif == "city" else 0.40)
            if self.motif == "planet":
                self.glow(hx, hy, 520, p["glow"], 0.45)
                pr = 230
                d.ellipse((hx - pr * 1.9, hy - pr * 0.45, hx + pr * 1.9, hy + pr * 0.45), outline=rgb(p["accent"], 200), width=10)
                d.ellipse((hx - pr, hy - pr, hx + pr, hy + pr), fill=rgb(mix(p["bg2"], p["accent"], 0.35)))
                self.glow(hx - pr * 0.35, hy - pr * 0.35, pr * 0.9, "#FFFFFF", 0.25)
                d = self.draw()
                d.arc((hx - pr * 1.9, hy - pr * 0.45, hx + pr * 1.9, hy + pr * 0.45), 0, 180, fill=rgb(p["accent"], 230), width=10)
            elif self.motif in ("sea", "desert") or self.pname in ("sunrise", "romance"):
                self.glow(W / 2, H * 0.60, 700, p["glow"], 0.6)
                d.ellipse((W / 2 - 210, H * 0.60 - 210, W / 2 + 210, H * 0.60 + 210), fill=rgb(mix(p["accent"], "#FFFFFF", 0.3)))
            else:
                self.glow(hx, hy, 480, p["glow"], 0.4)
                d.ellipse((hx - 170, hy - 170, hx + 170, hy + 170), fill=rgb(mix(p["accent"], "#FFFFFF", 0.55)))
            self.silhouettes()
            fog = self.layer()
            self.draw(fog).rectangle((0, H * 0.66, W, H * 0.74), fill=(255, 255, 255, 34))
            self.put(fog, 60)
            from PIL import Image
            g = Image.linear_gradient("L").resize((self.PW, int(self.PH * 0.42))).point(lambda v: int(v * 0.82))
            dark = Image.new("RGBA", g.size, (0, 0, 0, 255))
            dark.putalpha(g)
            lay = self.layer()
            lay.paste(dark, (0, self.PH - g.size[1]))
            self.img.alpha_composite(lay)
            self.grain(0.08)
            self.vignette(0.5)
        d = self.draw()
        if a.author:
            self.small(a.author, 170, p["sub"], 72, spaced=True)
        sl = self.series_line()
        top = int(H * 0.70)
        if sl:
            self.small(sl, top - 120, p["accent"], 50, spaced=True)
        y = self.text_block(a.title, "title", W - 2 * 150, H * 0.20, 3, 210, top, "center", p["ink"],
                            glow=(p["glow"], 26), shadow=("#000000", 20))
        if a.subtitle:
            self.text_block(a.subtitle, "small", W - 2 * 220, 200, 2, 60, y + 40, "center", p["sub"])
        if a.publisher:
            self.small(a.publisher, H - 130, p["sub"], 36, spaced=True)

    def silhouettes(self):
        p, rng = self.p, self.rng
        d = self.draw()
        far = mix(p["bg2"], "#000000", 0.25)
        near = mix(p["bg1"], "#000000", 0.6)
        if self.motif in ("mountains", "planet"):
            for k in range(4):
                base = H * (0.58 + k * 0.075)
                pts = [(0, base + rng.uniform(-60, 60)), (W, base + rng.uniform(-60, 60))]
                amp = 190 - k * 25
                for _ in range(7):
                    new = []
                    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                        new += [(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + rng.uniform(-amp, amp))]
                    new.append(pts[-1])
                    pts, amp = new, amp * 0.55
                d.polygon(pts + [(W, H), (0, H)], fill=rgb(mix(far, near, k / 3)))
        elif self.motif == "city":
            for k, (h0, h1) in enumerate(((420, 860), (260, 600))):
                x = -20
                col = mix(far, near, 0.4 + k * 0.6)
                while x < W:
                    bw = rng.randint(70, 180)
                    bh = rng.randint(h0, h1)
                    top = H * 0.67 - bh
                    d.rectangle((x, top, x + bw, H), fill=rgb(col))
                    if k == 1:
                        for wy in range(int(top) + 30, int(H * 0.64), 46):
                            for wx in range(x + 16, x + bw - 20, 34):
                                if rng.random() < 0.22:
                                    d.rectangle((wx, wy, wx + 14, wy + 22), fill=rgb(p["accent"], rng.randint(120, 220)))
                    x += bw + rng.randint(4, 16)
            d.rectangle((0, H * 0.67, W, H), fill=rgb(near))
        elif self.motif == "forest":
            for k in range(3):
                col = mix(far, near, k / 2)
                base = H * (0.70 + k * 0.07)
                x = -60
                while x < W + 60:
                    th = rng.randint(260, 560) * (1 + k * 0.25)
                    tw = th * 0.38
                    for t in range(4):
                        yy = base - th + t * th * 0.22
                        ww = tw * (0.45 + t * 0.2)
                        d.polygon([(x, yy), (x - ww / 2, yy + th * 0.35), (x + ww / 2, yy + th * 0.35)], fill=rgb(col))
                    d.rectangle((x - 8, base - 40, x + 8, H), fill=rgb(col))
                    x += rng.randint(50, 120)
                d.rectangle((0, base, W, H), fill=rgb(col))
        elif self.motif in ("desert", "sea"):
            for k in range(4):
                col = mix(far, near, k / 3)
                base = H * (0.62 + k * 0.08)
                a1, f1, ph1 = rng.uniform(30, 90), rng.uniform(0.002, 0.004), rng.uniform(0, 6)
                a2, f2, ph2 = rng.uniform(10, 40), rng.uniform(0.006, 0.01), rng.uniform(0, 6)
                if self.motif == "sea":
                    a1, a2 = a1 * 0.25, a2 * 0.3
                pts = [(x, base + a1 * math.sin(x * f1 + ph1) + a2 * math.sin(x * f2 + ph2)) for x in range(0, W + 20, 20)]
                d.polygon(pts + [(W, H), (0, H)], fill=rgb(col))

    def minimal(self):
        p, a = self.p, self.a
        rng = self.rng
        if a.art:
            self.apply_art(a.art)
            self.shade(0.55, top=False)
        else:
            self.fill(rgb(p["bg1"], 255), (0, 0, W, H))
            d = self.draw()
            variant = self.motif if self.motif in ("circle", "block") else rng.choice(["circle", "block"])
            if variant == "circle":
                r = int(W * 0.36)
                cx = W * (0.42 if self.rtl else 0.58)
                cy = H * 0.30
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgb(p["shape"]))
                d.ellipse((cx - r - 60, cy - r + 80, cx + r - 60, cy + r + 80), outline=rgb(p["ink"]), width=3)
            else:
                bw = int(W * 0.40)
                x0 = 0 if self.rtl else W - bw
                d.rectangle((x0, 0, x0 + bw, int(H * 0.58)), fill=rgb(p["shape"]))
                for k in range(5):
                    yy = 180 + k * 70
                    d.line([(x0 + 60, yy), (x0 + bw - 60, yy)], fill=rgb(p["bg1"]), width=4)
            self.grain(0.05)
        d = self.draw()
        if self.a.number:
            num = f"{int(self.a.number):02d}" if str(self.a.number).isdigit() else str(self.a.number)
            f = ts.load_font("readex", 200)
            x, anchor = self.x_for("start")
            ts.draw_text(d, (x, 150), num, f, rgb(p["accent"] if self.motif != "circle" else p["ink"]), anchor=anchor)
        top = int(H * 0.62)
        d.line([(self.m, top - 60), (self.m + 160, top - 60)] if not self.rtl else [(W - self.m - 160, top - 60), (W - self.m, top - 60)], fill=rgb(p["accent"]), width=8)
        y = self.text_block(a.title, "title", W - 2 * self.m, H * 0.22, 4, 180, top, "start", p["ink"], gap=1.1)
        y = self.text_block(a.subtitle, "small", W - 2 * self.m - 120, 240, 3, 62, y + 40, "start", p["sub"])
        if a.author:
            self.small(a.author, H - 230, p["ink"], 62, align="start", spaced=True)
        sl = a.series or ""
        if sl:
            self.small(sl, H - 230, p["sub"], 44, align="end", spaced=True, margin=self.m)
        if a.publisher:
            self.small(a.publisher, H - 140, p["sub"], 36, align="end", spaced=True)

    def leaf(self, d, bx, by, length, width, ang, color, vein):
        pts_top, pts_bot = [], []
        for i in range(21):
            t = i / 20
            x = t * length
            yv = width * math.sin(math.pi * t) * (1 - 0.3 * t)
            pts_top.append((x, yv))
            pts_bot.append((x, -yv))
        pts = pts_top + pts_bot[::-1]
        ca, sa = math.cos(ang), math.sin(ang)
        rot = [(bx + x * ca - y * sa, by + x * sa + y * ca) for x, y in pts]
        d.polygon(rot, fill=color)
        d.line([(bx, by), (bx + length * ca, by + length * sa)], fill=vein, width=4)

    def nature(self):
        p, a = self.p, self.a
        rng = self.rng
        if a.art:
            self.apply_art(a.art)
            self.shade(0.4)
        else:
            self.gradient(p["bg1"], p["bg2"])
            blobs = self.layer()
            bd = self.draw(blobs)
            for _ in range(4):
                cx, cy, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(300, 600)
                bd.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=rgb(rng.choice(p["leaves"]), 28))
            self.put(blobs, 110)
            d = self.draw()
            for (cx, cy, base_ang) in ((W if not self.rtl else 0, 0, 2.3 if not self.rtl else 0.8), (0 if not self.rtl else W, H, -0.8 if not self.rtl else -2.3)):
                for _ in range(22):
                    ang = base_ang + rng.uniform(-1.0, 1.0)
                    length = rng.uniform(380, 680)
                    col = rng.choice(p["leaves"])
                    self.leaf(d, cx + rng.uniform(-90, 90), cy + rng.uniform(-90, 90), length, length * 0.24, ang, rgb(col, 235), rgb(mix(col, "#FFFFFF", 0.35), 220))
                for _ in range(8):
                    x = cx + rng.uniform(-420, 420)
                    y = cy + rng.uniform(-420, 420)
                    r = rng.uniform(10, 20)
                    d.ellipse((x - r, y - r, x + r, y + r), fill=rgb(p["accent"], 220))
            self.grain(0.035)
        top = int(H * 0.38)
        sl = self.series_line()
        if sl:
            self.small(sl, top - 160, p["accent"], 52, spaced=True)
        y = self.text_block(a.title, "title", W - 2 * 210, H * 0.26, 4, 190, top, "center", p["ink"], gap=1.12)
        d = self.draw()
        d.line([(W / 2 - 120, y + 50), (W / 2 + 120, y + 50)], fill=rgb(p["accent"]), width=6)
        self.text_block(a.subtitle, "small", W - 2 * 260, 260, 3, 64, y + 110, "center", p["sub"])
        if a.author:
            self.text_block(a.author, "small", W - 2 * 240, 170, 2, 70, H - 330, "center", p["ink"])

    def academic(self):
        p, a = self.p, self.a
        split = int(H * 0.60)
        if a.art:
            self.apply_art(a.art)
            self.shade(0.5, bottom=False)
        else:
            self.fill(rgb(p["bg1"], 255), (0, 0, W, split))
            self.pattern(self.motif if self.motif in ("grid", "hex", "dots") else "grid", p["pattern"], 90)
            self.glow(W * 0.5, split * 0.4, W * 0.8, mix(p["bg1"], "#FFFFFF", 0.3), 0.25)
        self.fill(rgb(p["bg2"], 255), (0, split, W, H))
        d = self.draw()
        d.rectangle((0, split, W, split + 28), fill=rgb(p["accent"]))
        th = self.text_block(a.title, "title", W - 2 * self.m, split * 0.5, 4, 170, 0, measure_only=True, gap=1.12)
        sh = self.text_block(a.subtitle, "small", W - 2 * self.m - 100, 230, 3, 62, 0, measure_only=True) if a.subtitle else 0
        y = split - 110 - th - (sh + 40 if sh else 0)
        y = self.text_block(a.title, "title", W - 2 * self.m, split * 0.5, 4, 170, y, "start", p["ink"], gap=1.12)
        self.text_block(a.subtitle, "small", W - 2 * self.m - 100, 230, 3, 62, y + 40, "start", p["sub"])
        sl = self.series_line()
        if sl:
            self.small(sl, 150, p["sub"], 50, align="start", spaced=True)
        if a.author:
            self.text_block(a.author, "small", W - 2 * self.m, 200, 2, 74, split + 170, "start", p["dark"])
        level = self.age_text()
        if level:
            self.small(level, split + 330, p["accent"], 50, align="start")
        # emblem: stacked book lines
        ex = self.m + 120 if self.rtl else W - self.m - 120
        ey = H - 300
        for k in range(4):
            d.rounded_rectangle((ex - 120 + k * 10, ey - 40 * k - 34, ex + 120 - k * 10, ey - 40 * k), 8, fill=rgb(mix(p["dark"], p["bg2"], k * 0.22)))
        if a.publisher:
            self.small(a.publisher, H - 160, p["dark"], 40, align="start", spaced=True)

    def render(self):
        getattr(self, self.layout)()
        return self.img.convert("RGB")


# ------------------------------------------------------------------ SVG fallback (no Pillow)

def svg_cover(a, niche: str, palette: str) -> str:
    from xml.sax.saxutils import escape
    p = P[palette]
    lang = a.lang or ts.guess_lang(a.title)
    rtl = ts.is_rtl_lang(lang)
    fam = "'Amiri','Noto Naskh Arabic','Times New Roman',serif" if rtl else "'Playfair Display',Georgia,serif"
    words = a.title.split()
    lines, cur = [], ""
    per = 14 if len(a.title) > 30 else 18
    for w in words:
        if len(cur) + len(w) + 1 > per and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    size = 170 if len(lines) <= 2 else 130
    y0 = H * 0.45 - (len(lines) - 1) * size * 0.6
    ink = p.get("ink", "#FFFFFF")
    acc = p.get("accent", "#C9A24A")
    tspans = "".join(f'<text x="{W/2}" y="{y0 + i*size*1.2:.0f}" font-size="{size}" text-anchor="middle" fill="{ink}" font-weight="700">{escape(ln)}</text>' for i, ln in enumerate(lines))
    sub = f'<text x="{W/2}" y="{y0 + len(lines)*size*1.2 + 60:.0f}" font-size="64" text-anchor="middle" fill="{p.get("sub", ink)}">{escape(a.subtitle)}</text>' if a.subtitle else ""
    auth = f'<text x="{W/2}" y="{H-280}" font-size="76" text-anchor="middle" fill="{acc}">{escape(a.author)}</text>' if a.author else ""
    direction = ' direction="rtl"' if rtl else ""
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{fam}"{direction}>
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{p['bg1']}"/><stop offset="1" stop-color="{p.get('bg2', p['bg1'])}"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect x="70" y="70" width="{W-140}" height="{H-140}" fill="none" stroke="{acc}" stroke-width="5"/>
<rect x="100" y="100" width="{W-200}" height="{H-200}" fill="none" stroke="{acc}" stroke-width="2"/>
{tspans}{sub}{auth}
</svg>'''


# ------------------------------------------------------------------ main

def choose(a, i: int = 0) -> tuple[str, str, int]:
    """(niche, palette, seed) of variant i (0-based): build() and the print cover use the same choice."""
    niche = resolve_niche(a.niche)
    palettes = N[niche][2]
    seed = a.seed if a.seed is not None else int(hashlib.md5((a.title + (a.series or "")).encode()).hexdigest()[:8], 16)
    if a.palette:
        pal = a.palette if a.palette in P else palettes[0]
    else:
        start = 0
        if a.number and a.vary_by_number and str(a.number).isdigit():
            start = int(a.number) - 1
        pal = palettes[(start + i) % len(palettes)]
    return niche, pal, seed + i * 7919


def render_panel(a, width_in: float, height_in: float, dpi: int = 300, variant: int = 1, bleed_in: float = 0.0,
                 textless: bool = False):
    """The cover design at print size (Pillow image, width_in x height_in at dpi).

    The layout is computed on a 1600 px wide logical canvas with the panel's proportions and drawn
    at full resolution, so type stays sharp. bleed_in moves frames away from the trim line.
    textless=True draws only the background (used behind the back cover)."""
    global H
    import copy
    niche, pal, seed = choose(a, max(0, variant - 1))
    b = copy.copy(a)
    if textless:
        b.title = b.subtitle = b.author = b.series = b.number = b.publisher = b.age = ""
    saved = H
    H = round(W * height_in / width_in)
    try:
        scale = width_in * dpi / W
        img = Cover(b, niche, pal, seed, scale=scale, bleed=round(bleed_in * W / width_in)).render()
    finally:
        H = saved
    size = (round(width_in * dpi), round(height_in * dpi))
    if img.size != size:
        from PIL import Image
        img = img.resize(size, Image.LANCZOS)
    return img, niche, pal


def build(a) -> dict:
    niche = resolve_niche(a.niche)
    palettes = N[niche][2]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        import PIL  # noqa: F401
        have_pil = True
    except ImportError:
        have_pil = False
    results, used = [], []
    count = max(1, a.variants)
    picks = [a.pick - 1] if a.pick else range(count)
    for i in picks:
        _, pal, seed = choose(a, i)
        used.append(pal)
        target = out if count == 1 or a.pick else out.with_name(f"{out.stem}_v{i + 1}{out.suffix}")
        if have_pil:
            img = Cover(a, niche, pal, seed).render()
            img.save(target.with_suffix(".jpg"), "JPEG", quality=92, optimize=True)
            results.append(str(target.with_suffix(".jpg")))
        else:
            target = target.with_suffix(".svg")
            target.write_text(svg_cover(a, niche, pal), encoding="utf-8")
            results.append(str(target))
    preview = None
    if have_pil and count > 1 and not a.pick:
        from PIL import Image, ImageDraw
        tw, th = 480, 768
        sheet = Image.new("RGB", (count * (tw + 30) + 30, th + 60), (235, 235, 235))
        for i, f in enumerate(results):
            im = Image.open(f).resize((tw, th))
            sheet.paste(im, (30 + i * (tw + 30), 30))
            ImageDraw.Draw(sheet).text((30 + i * (tw + 30), 6), f"v{i + 1}", fill=(40, 40, 40))
        preview = str(out.with_name(f"{out.stem}_preview.jpg"))
        sheet.save(preview, "JPEG", quality=85)
    return {"niche": niche, "layout": a.layout or N[niche][0], "palettes": palettes, "files": results, "file_palettes": used,
            "preview": preview, "renderer": "pillow+raqm" if have_pil and ts.raqm_available() else ("pillow" if have_pil else "svg")}


def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--title", help="book title (required unless --list)")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--author", default="")
    ap.add_argument("--series", default="", help="series name")
    ap.add_argument("--number", default="", help="volume number in the series")
    ap.add_argument("--niche", default="general", help="niche key or a word like 'رواية بوليسية' (see --list)")
    ap.add_argument("--lang", default="", help="BCP-47 language code; guessed from the title if empty")
    ap.add_argument("--age", default="", help="children's age band, e.g. 6-8, or 'all'")
    ap.add_argument("--publisher", default="")
    ap.add_argument("--art", default="", help="background illustration (no text in it)")
    ap.add_argument("--palette", default="", help="force a palette name")
    ap.add_argument("--layout", default="", choices=["", "classic", "geometric", "bold", "kids", "cinematic", "minimal", "nature", "academic"])
    ap.add_argument("--variants", type=int, default=1, help="make N covers with different palettes + a preview sheet")
    ap.add_argument("--vary-by-number", action="store_true", help="series: each volume takes the next palette")
    ap.add_argument("--pick", type=int, default=0, help="draw only variant N of a --variants set (the one the user chose)")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default="cover.jpg")
    ap.add_argument("--list", action="store_true", help="list niches and palettes")
    return ap


def main(argv=None):
    a = parser().parse_args(argv)
    if a.list:
        for k, v in N.items():
            print(f"{k:20s} layout={v[0]:10s} motif={v[1]:13s} palettes={', '.join(v[2])}")
        return 0
    if not a.title:
        parser().error("--title is required")
    print(json.dumps(build(a), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
