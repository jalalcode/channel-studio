#!/usr/bin/env python3
"""Data charts for books: bar, hbar, line, pie, donut -> SVG (standard library) and PNG (Pillow).

    python make_chart.py spec.json --out images/sales.svg          # SVG only
    python make_chart.py spec.json --out images/sales.svg --png    # also images/sales.png
    python make_chart.py --spec '{"type":"pie","labels":["A","B"],"values":[60,40]}' --out c.svg

spec.json:
    {"type": "bar", "title": "...", "lang": "ar", "unit": "%",
     "labels": ["2022", "2023", "2024"],
     "values": [12, 18, 25]}                         # one series
    or "series": [{"name": "Morocco", "values": [..]}, {"name": "Egypt", "values": [..]}]

SVG text is laid out by the e-reader, so every script (Arabic included) renders correctly. Use the
PNG when the book targets Kindle or older readers, which show SVG unreliably.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textshape as ts  # noqa: E402

COLORS = ["#2B59C3", "#E8833A", "#3F9A6B", "#D6455D", "#8E6CC2", "#C9A227", "#3AA6B9", "#7A7F87"]
INK, MUTED, GRID, BG = "#1F2430", "#5C6370", "#E3E6EB", "#FFFFFF"


def fmt(v: float, unit: str = "") -> str:
    s = f"{v:,.0f}" if abs(v) >= 100 or float(v).is_integer() else f"{v:,.1f}"
    return s + unit if unit in ("%", "٪") else (f"{s} {unit}".strip())


def nice_max(v: float) -> float:
    if v <= 0:
        return 1
    exp = 10 ** math.floor(math.log10(v))
    for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if m * exp >= v:
            return m * exp
    return 10 * exp


class Canvas:
    """Collects primitives once, renders them to SVG or Pillow."""

    def __init__(self, w, h):
        self.w, self.h, self.items = w, h, []

    def rect(self, x, y, w, h, fill, r=0):
        self.items.append(("rect", x, y, w, h, fill, r))

    def line(self, x1, y1, x2, y2, stroke, width=2):
        self.items.append(("line", x1, y1, x2, y2, stroke, width))

    def poly(self, pts, stroke, width=4):
        self.items.append(("poly", pts, stroke, width))

    def circle(self, cx, cy, r, fill):
        self.items.append(("circle", cx, cy, r, fill))

    def wedge(self, cx, cy, r, a0, a1, fill, inner=0):
        self.items.append(("wedge", cx, cy, r, a0, a1, fill, inner))

    def text(self, x, y, s, size, fill=INK, anchor="middle", bold=False):
        self.items.append(("text", x, y, str(s), size, fill, anchor, bold))

    # --- SVG
    def svg(self, lang: str) -> str:
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
               f'font-family="\'Noto Sans\', \'Segoe UI\', Tahoma, Arial, sans-serif" lang="{escape(lang)}" role="img">',
               f'<rect width="{self.w}" height="{self.h}" fill="{BG}"/>']
        for it in self.items:
            k = it[0]
            if k == "rect":
                _, x, y, w, h, f, r = it
                out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{max(h, 0):.1f}" rx="{r}" fill="{f}"/>')
            elif k == "line":
                _, x1, y1, x2, y2, s, wd = it
                out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{s}" stroke-width="{wd}"/>')
            elif k == "poly":
                _, pts, s, wd = it
                p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
                out.append(f'<polyline points="{p}" fill="none" stroke="{s}" stroke-width="{wd}" stroke-linejoin="round" stroke-linecap="round"/>')
            elif k == "circle":
                _, cx, cy, r, f = it
                out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{f}"/>')
            elif k == "wedge":
                _, cx, cy, r, a0, a1, f, inner = it
                out.append(f'<path d="{wedge_path(cx, cy, r, a0, a1, inner)}" fill="{f}" stroke="{BG}" stroke-width="3"/>')
            elif k == "text":
                _, x, y, s, size, f, anchor, bold = it
                rtl = ts.has_rtl(s)
                # with direction="rtl", "start" is the right edge
                a = {"left": "end" if rtl else "start", "middle": "middle", "right": "start" if rtl else "end"}[anchor]
                w = ' font-weight="bold"' if bold else ""
                dr = ' direction="rtl" unicode-bidi="embed"' if rtl else ""
                out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{f}" text-anchor="{a}"{dr}{w}>{escape(s)}</text>')
        out.append("</svg>")
        return "\n".join(out)

    # --- PNG
    def png(self, path: Path, scale=2):
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (self.w * scale, self.h * scale), BG)
        d = ImageDraw.Draw(img)
        S = scale
        for it in self.items:
            k = it[0]
            if k == "rect":
                _, x, y, w, h, f, r = it
                if w > 0 and h > 0:
                    d.rounded_rectangle((x * S, y * S, (x + w) * S, (y + h) * S), r * S, fill=f)
            elif k == "line":
                _, x1, y1, x2, y2, s, wd = it
                d.line((x1 * S, y1 * S, x2 * S, y2 * S), fill=s, width=int(wd * S))
            elif k == "poly":
                _, pts, s, wd = it
                d.line([(x * S, y * S) for x, y in pts], fill=s, width=int(wd * S), joint="curve")
            elif k == "circle":
                _, cx, cy, r, f = it
                d.ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), fill=f)
            elif k == "wedge":
                _, cx, cy, r, a0, a1, f, inner = it
                d.pieslice(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), a0 - 90, a1 - 90, fill=f, outline=BG, width=3 * S)
            elif k == "text":
                _, x, y, s, size, f, anchor, bold = it
                font = ts.load_font(ts.resolve_font_name("readex" if bold else "readex-medium", s), int(size * S))
                ts.draw_text(d, (x * S, y * S), s, font, f, anchor={"left": "ls", "middle": "ms", "right": "rs"}[anchor])
        for it in self.items:  # donut holes on top
            if it[0] == "wedge" and it[7]:
                _, cx, cy, r, a0, a1, f, inner = it
                d.ellipse(((cx - inner) * S, (cy - inner) * S, (cx + inner) * S, (cy + inner) * S), fill=BG)
        for it in self.items:  # labels over donut holes again
            if it[0] == "text" and any(w[0] == "wedge" and w[7] for w in self.items):
                _, x, y, s, size, f, anchor, bold = it
                if bold and abs(y - self.h / 2) < self.h * 0.2:
                    font = ts.load_font(ts.resolve_font_name("readex", s), int(size * S))
                    ts.draw_text(d, (x * S, y * S), s, font, f, anchor="ms")
        img.save(path)


def wedge_path(cx, cy, r, a0, a1, inner=0):
    def pt(rad, ang):
        a = math.radians(ang - 90)
        return cx + rad * math.cos(a), cy + rad * math.sin(a)
    large = 1 if a1 - a0 > 180 else 0
    x0, y0 = pt(r, a0)
    x1, y1 = pt(r, a1)
    if a1 - a0 >= 359.99:
        return f"M{cx - r},{cy} a{r},{r} 0 1,0 {2 * r},0 a{r},{r} 0 1,0 {-2 * r},0"
    if inner:
        xi1, yi1 = pt(inner, a1)
        xi0, yi0 = pt(inner, a0)
        return (f"M{x0:.1f},{y0:.1f} A{r},{r} 0 {large},1 {x1:.1f},{y1:.1f} L{xi1:.1f},{yi1:.1f} "
                f"A{inner},{inner} 0 {large},0 {xi0:.1f},{yi0:.1f} Z")
    return f"M{cx},{cy} L{x0:.1f},{y0:.1f} A{r},{r} 0 {large},1 {x1:.1f},{y1:.1f} Z"


def series_of(spec):
    if spec.get("series"):
        return spec["series"]
    return [{"name": spec.get("name", ""), "values": spec["values"]}]


def chart(spec: dict) -> Canvas:
    kind = spec.get("type", "bar")
    lang = spec.get("lang") or ts.guess_lang(" ".join(map(str, spec.get("labels", []))) + spec.get("title", ""))
    rtl = ts.is_rtl_lang(lang)
    W, H = int(spec.get("width", 1200)), int(spec.get("height", 750))
    c = Canvas(W, H)
    unit = spec.get("unit", "")
    top = 70
    if spec.get("title"):
        c.text(W / 2, 52, spec["title"], 34, INK, "middle", True)
        top = 110
    labels = [str(x) for x in spec.get("labels", [])]
    ser = series_of(spec)
    colors = spec.get("colors") or COLORS
    legend_h = 50 if len(ser) > 1 and kind in ("bar", "line", "hbar") else 0

    if kind in ("pie", "donut"):
        vals = ser[0]["values"]
        total = sum(vals) or 1
        r = min(W * 0.28, (H - top - 40) / 2)
        cx = W * (0.68 if rtl else 0.32)
        cy = top + (H - top) / 2 - 10
        a = 0.0
        for i, v in enumerate(vals):
            span = 360 * v / total
            c.wedge(cx, cy, r, a, a + span, colors[i % len(colors)], r * 0.55 if kind == "donut" else 0)
            a += span
        if kind == "donut" and spec.get("center"):
            c.text(cx, cy + 14, spec["center"], 40, INK, "middle", True)
        lx = W * (0.08 if rtl else 0.62)
        n = len(vals)
        ly = cy - (n - 1) * 30
        for i, (lab, v) in enumerate(zip(labels, vals)):
            y = ly + i * 60
            pct = f"{100 * v / total:.0f}%"
            if rtl:
                c.rect(lx + 330, y - 24, 30, 30, colors[i % len(colors)], 6)
                c.text(lx + 315, y, f"{lab} — {pct}", 28, INK, "right")
            else:
                c.rect(lx, y - 24, 30, 30, colors[i % len(colors)], 6)
                c.text(lx + 45, y, f"{lab} — {pct}", 28, INK, "left")
        return c

    all_vals = [v for s in ser for v in s["values"]]
    vmax = nice_max(max(all_vals + [0]) * 1.05)
    if kind == "hbar":
        n = len(labels)
        left, right = (90, W - 300) if rtl else (300, W - 90)
        bottom = H - 60 - legend_h
        band = (bottom - top) / max(n, 1)
        bh = band * 0.62 / len(ser)
        for gx in range(0, 5):
            v = vmax * gx / 4
            x = (right - (right - left) * gx / 4) if rtl else (left + (right - left) * gx / 4)
            c.line(x, top, x, bottom, GRID, 2)
            c.text(x, bottom + 36, fmt(v, unit), 22, MUTED, "middle")
        for i, lab in enumerate(labels):
            y0 = top + i * band + band * 0.19
            c.text(right + 20 if rtl else left - 20, y0 + band * 0.31 + 9, lab, 26, INK, "left" if rtl else "right")
            for j, s in enumerate(ser):
                v = s["values"][i]
                bw = (right - left) * v / vmax
                y = y0 + j * bh
                if rtl:
                    c.rect(right - bw, y, bw, bh - 4, colors[j % len(colors)], 6)
                    c.text(right - bw - 10, y + bh / 2 + 8, fmt(v, unit), 22, INK, "right")
                else:
                    c.rect(left, y, bw, bh - 4, colors[j % len(colors)], 6)
                    c.text(left + bw + 10, y + bh / 2 + 8, fmt(v, unit), 22, INK, "left")
    else:
        n = len(labels)
        left, right = (80, W - 120) if rtl else (120, W - 80)
        bottom = H - 80 - legend_h
        order = list(range(n))[::-1] if rtl else list(range(n))
        for gy in range(0, 5):
            v = vmax * gy / 4
            y = bottom - (bottom - top) * gy / 4
            c.line(left, y, right, y, GRID, 2)
            c.text(right + 14 if rtl else left - 14, y + 8, fmt(v, unit), 22, MUTED, "left" if rtl else "right")
        band = (right - left) / max(n, 1)
        if kind == "bar":
            bw = band * 0.64 / len(ser)
            for pos, i in enumerate(order):
                x0 = left + pos * band + band * 0.18
                c.text(left + pos * band + band / 2, bottom + 40, labels[i], 24, INK, "middle")
                for j, s in enumerate(ser):
                    v = s["values"][i]
                    h = (bottom - top) * v / vmax
                    jj = (len(ser) - 1 - j) if rtl else j
                    x = x0 + jj * bw
                    c.rect(x, bottom - h, bw - 6, h, colors[j % len(colors)], 6)
                    c.text(x + (bw - 6) / 2, bottom - h - 12, fmt(v, unit), 22, INK, "middle")
        else:  # line
            for j, s in enumerate(ser):
                pts = []
                for pos, i in enumerate(order):
                    x = left + pos * band + band / 2
                    y = bottom - (bottom - top) * s["values"][i] / vmax
                    pts.append((x, y))
                c.poly(pts, colors[j % len(colors)], 5)
                for (x, y), i in zip(pts, order):
                    c.circle(x, y, 8, colors[j % len(colors)])
                    if len(ser) == 1:
                        c.text(x, y - 18, fmt(s["values"][i], unit), 22, INK, "middle")
            for pos, i in enumerate(order):
                c.text(left + pos * band + band / 2, bottom + 40, labels[i], 24, INK, "middle")
        c.line(left, bottom, right, bottom, MUTED, 2)
    if legend_h:
        x = W - 80 if rtl else 80
        y = H - 30
        for j, s in enumerate(ser):
            name = s.get("name", f"{j + 1}")
            if rtl:
                c.rect(x - 26, y - 22, 26, 26, colors[j % len(colors)], 5)
                c.text(x - 38, y, name, 24, INK, "right")
                x -= 60 + 16 * len(name)
            else:
                c.rect(x, y - 22, 26, 26, colors[j % len(colors)], 5)
                c.text(x + 38, y, name, 24, INK, "left")
                x += 60 + 16 * len(name)
    return c


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec_file", nargs="?", help="JSON spec file")
    ap.add_argument("--spec", help="JSON spec as a string")
    ap.add_argument("--out", required=True, help="output .svg path")
    ap.add_argument("--png", action="store_true", help="also write a PNG next to the SVG (needs Pillow)")
    a = ap.parse_args(argv)
    spec = json.loads(a.spec) if a.spec else json.loads(Path(a.spec_file).read_text(encoding="utf-8"))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    c = chart(spec)
    lang = spec.get("lang") or ts.guess_lang(" ".join(map(str, spec.get("labels", []))) + spec.get("title", ""))
    out.with_suffix(".svg").write_text(c.svg(lang), encoding="utf-8")
    print(f"chart: {out.with_suffix('.svg')}")
    if a.png:
        try:
            c.png(out.with_suffix(".png"))
            print(f"chart: {out.with_suffix('.png')}")
        except ImportError:
            print("Pillow is not installed: PNG skipped", file=sys.stderr)


if __name__ == "__main__":
    main()
