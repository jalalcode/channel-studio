"""Add Arabic presentation forms (U+FB50-FDFF, U+FE70-FEFF) to the bundled fonts.

Pillow without libraqm (the usual Windows wheel) cannot shape Arabic, so frames.py shapes
the text with arabic-reshaper, which emits presentation-form code points. Readex Pro has
no glyphs for those, so the text came out as boxes. This maps each presentation form to
the glyph HarfBuzz picks for that letter in that position (ZWJ forces the joining form).

Run once after replacing a font:
    uv run --with fonttools --with uharfbuzz python scripts/add_presentation_forms.py
"""
import sys
import unicodedata
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
ZWJ = "‍"
CONTEXT = {"<isolated>": ("", ""), "<final>": (ZWJ, ""), "<initial>": ("", ZWJ), "<medial>": (ZWJ, ZWJ)}
RANGES = [range(0xFB50, 0xFE00), range(0xFE70, 0xFF00)]


def shaped_glyphs(hb_font: hb.Font, text: str) -> list[int]:
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb_font, buf, {})
    return [g.codepoint for g in buf.glyph_infos]


def patch(path: Path) -> int:
    font = TTFont(path)
    data = path.read_bytes()
    hb_font = hb.Font(hb.Face(data))
    order = font.getGlyphOrder()
    cmap = font.getBestCmap()
    zwj_gids = {gid for gid in shaped_glyphs(hb_font, ZWJ)}  # ZWJ itself may shape to a glyph

    added: dict[int, str] = {}
    for cp in (c for r in RANGES for c in r):
        if cp in cmap:
            continue
        decomp = unicodedata.decomposition(chr(cp)).split()
        if not decomp or decomp[0] not in CONTEXT:
            continue
        base = "".join(chr(int(h, 16)) for h in decomp[1:])
        if not all(ord(ch) in cmap for ch in base):
            continue
        before, after = CONTEXT[decomp[0]]
        gids = [g for g in shaped_glyphs(hb_font, before + base + after) if g not in zwj_gids]
        if len(gids) == 1 and gids[0] != 0:  # one real glyph: the form (or ligature) exists
            added[cp] = order[gids[0]]

    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap.update(added)
    font.save(path)
    return len(added)


if __name__ == "__main__":
    for f in sorted(FONTS.glob("*.ttf")):
        print(f"{f.name}: +{patch(f)} presentation forms")
    sys.exit(0)
