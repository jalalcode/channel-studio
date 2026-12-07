"""Draws one 1080x1920 still per scene with Pillow (Arabic shaping via raqm)."""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

from app.core.config import get_settings

W, H = 1080, 1920
BG = (20, 16, 14)
ACCENTS = [(255, 106, 61), (255, 194, 26), (167, 139, 250), (46, 230, 182)]
INK = (243, 236, 230)
MUTE = (201, 184, 170)
RAQM = features.check("raqm")

# Layout. The bottom ~25% of a vertical video is covered by player controls and by
# the TikTok/Reels/Shorts overlays (description, buttons), so text stays above it.
KEYWORD_CENTER = 640
CAPTION_BOTTOM = 1400
CAPTION_MAX_LINES = 4


@lru_cache
def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    path = get_settings().fonts_dir / f"ReadexPro-{weight}.ttf"
    engine = ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC
    return ImageFont.truetype(str(path), size, layout_engine=engine)


@lru_cache
def _reshaper():
    import arabic_reshaper
    from arabic_reshaper.ligatures import LIGATURES

    # Only the lam-alef ligatures: the bundled fonts carry presentation forms for those
    # (scripts/add_presentation_forms.py) and not for the decorative ones (ﷲ, ﷺ…).
    lam_alef = {"ARABIC LIGATURE LAM WITH ALEF", "ARABIC LIGATURE LAM WITH ALEF WITH HAMZA ABOVE",
                "ARABIC LIGATURE LAM WITH ALEF WITH HAMZA BELOW", "ARABIC LIGATURE LAM WITH ALEF WITH MADDA ABOVE"}
    config = {name: name in lam_alef for name, _ in LIGATURES}
    return arabic_reshaper.ArabicReshaper(configuration=config)


def _visual(text: str) -> str:
    """Without raqm (the usual Windows Pillow), shape and reorder Arabic ourselves."""
    if RAQM:
        return text
    from bidi.algorithm import get_display

    return get_display(_reshaper().reshape(text))


def _kw() -> dict:
    return {"direction": "rtl"} if RAQM else {}


def _width(draw: ImageDraw.ImageDraw, text: str, f) -> float:
    return draw.textlength(_visual(text), font=f, **_kw())


def wrap(draw: ImageDraw.ImageDraw, text: str, f, max_w: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and _width(draw, trial, f) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def _center_lines(draw, lines, f, top: int, fill, gap: float = 1.25) -> int:
    lh = int(f.size * gap)
    for i, line in enumerate(lines):
        draw.text((W // 2, top + i * lh), _visual(line), font=f, fill=fill, anchor="ma", **_kw())
    return top + len(lines) * lh


def _background(accent: tuple[int, int, int], seed: int) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    # soft glow in the accent colour, position varies per scene
    glow = Image.new("RGB", (W, H), BG)
    g = ImageDraw.Draw(glow)
    cx = [820, 260, 700, 380][seed % 4]
    cy = [420, 560, 1500, 1350][seed % 4]
    dim = tuple(int(BG[i] + (accent[i] - BG[i]) * 0.55) for i in range(3))
    g.ellipse((cx - 520, cy - 520, cx + 520, cy + 520), fill=dim)
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    img = Image.blend(img, glow, 0.85)
    # vertical shade so captions stay readable
    shade = Image.linear_gradient("L").resize((W, H))
    img = Image.composite(Image.new("RGB", (W, H), (10, 8, 7)), img, shade.point(lambda v: int(v * 0.55)))
    return img


def draw_scene(out: Path, *, channel: str, onscreen: str, narration: str, index: int, total: int) -> None:
    accent = ACCENTS[index % len(ACCENTS)]
    img = _background(accent, index)
    d = ImageDraw.Draw(img)

    # top: progress segments + channel name
    pad, gap = 70, 12
    seg_w = (W - 2 * pad - gap * (total - 1)) / max(total, 1)
    for i in range(total):
        # RTL: first scene on the right
        x1 = W - pad - i * (seg_w + gap)
        d.rounded_rectangle((x1 - seg_w, 90, x1, 102), radius=6, fill=accent if i <= index else (70, 56, 46))
    _center_lines(d, [channel], font("Medium", 40), 140, MUTE)

    # centre: keyword
    size = 170
    while size > 80:
        f = font("Bold", size)
        lines = wrap(d, onscreen, f, W - 160)
        if len(lines) <= 3 and all(_width(d, ln, f) <= W - 160 for ln in lines):
            break
        size -= 10
    f = font("Bold", size)
    lines = wrap(d, onscreen, f, W - 160)[:3]
    block_h = int(len(lines) * size * 1.25)
    top = KEYWORD_CENTER - block_h // 2
    bottom = _center_lines(d, lines, f, top, INK)
    d.rounded_rectangle((W // 2 - 90, bottom + 20, W // 2 + 90, bottom + 34), radius=7, fill=accent)

    # bottom: narration caption
    if narration:
        # long lines get a smaller font rather than losing words
        csize = 56
        while True:
            cf = font("Medium", csize)
            clines = wrap(d, narration, cf, W - 220)
            if len(clines) <= CAPTION_MAX_LINES or csize <= 40:
                break
            csize -= 4
        if len(clines) > CAPTION_MAX_LINES:
            clines = clines[:CAPTION_MAX_LINES]
            clines[-1] += "…"
        lh = int(csize * 1.45)
        box_h = len(clines) * lh + 70
        y0 = CAPTION_BOTTOM - box_h
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(overlay).rounded_rectangle((70, y0, W - 70, CAPTION_BOTTOM), radius=36, fill=(12, 9, 8, 200))
        img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))
        d = ImageDraw.Draw(img)
        _center_lines(d, clines, cf, y0 + 35, INK, gap=1.45)

    d.text((W // 2, CAPTION_BOTTOM + 30), f"{index + 1} / {total}", font=font("Medium", 34), fill=MUTE, anchor="ma")
    img.save(out, "PNG", optimize=False)
