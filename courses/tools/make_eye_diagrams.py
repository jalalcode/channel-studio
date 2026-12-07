"""Draws the unit-5 diagrams of the makeup course: brows by face shape, the
eyeshadow map, eyeshadow by eye shape, eyeliner by eye shape."""
import sys, pathlib
from make_face_diagrams import INK, ACC, SKIN, label
from make_shape_diagrams import SHAPES, EYES, face, smooth, page, eye_shape
from make_contour_diagrams import DEFS, TAN

LIGHT, LID, CREASE, DEEP = "#fff1d9", "#d2a679", "#9c6a4f", "#4f3026"

def t(x, y, s, size=18, w="normal", fill=INK, anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{w}" fill="{fill}" direction="rtl">{s}</text>'

# ---------- brows by face shape ----------
BROWS = {  # (arch height, arch position 0-1, tail drop, thickness, angular)
    "oval": (14, 0.62, 6, 9, 0), "round": (24, 0.66, 12, 9, 1), "square": (16, 0.62, 8, 10, 0),
    "heart": (12, 0.58, 6, 9, 0), "oblong": (4, 0.65, 2, 10, 0), "diamond": (18, 0.6, 9, 9, 0),
}
BROW_NOTE = {
    "oval": "قوس ناعم معتدل، وتجنّب المبالغة", "round": "قوس عالٍ زاويّ يطيل الوجه",
    "square": "قوس منحنٍ يليّن زوايا الفك", "heart": "قوس ناعم منخفض، وحاجب ممتلئ",
    "oblong": "حاجب مستقيم تقريباً بذيل ممتد يعرّض الوجه", "diamond": "قوس منحنٍ يوسّع الجبهة بصرياً",
}

def brow(x_in, x_out, y, arch, pos, drop, th, ang, side):
    """One brow from inner x to outer x (side=+1 right of face, -1 left)."""
    w = x_out - x_in
    ax, ay = x_in + w*pos, y - arch
    ex, ey = x_out, y + drop - arch*0.2
    if ang:
        top = f"M{x_in},{y} L{ax},{ay} L{ex},{ey}"
        bot = f"L{ex-side*3},{ey+5} L{ax},{ay+th} L{x_in},{y+th}Z"
    else:
        top = f"M{x_in},{y} Q{x_in+w*pos*0.6},{ay-2} {ax},{ay} Q{x_in+w*(pos+1)/2},{ay} {ex},{ey}"
        bot = f"Q{x_in+w*(pos+1)/2},{ay+th*0.7} {ax},{ay+th*0.7} Q{x_in+w*pos*0.6},{ay+th*0.7} {x_in},{y+th}Z"
    return f'<path d="{top} {bot}" fill="#4f3026"/>'

def brows_grid():
    b = ""
    for i, (key, ar, en, (F, C, J, chin, L, sharp), _) in enumerate(SHAPES):
        col, row = i % 3, i // 3
        cx, top = 180 + col*320, 120 + row*400 + (270-L)/2
        path = smooth(face(cx, top, F, C, J, chin, L, sharp))
        b += f'<path d="{path}" fill="{SKIN}" stroke="#c98f7c" stroke-width="3"/>'
        y = top + L*0.33
        arch, pos, drop, th, ang = BROWS[key]
        ext = 10 if key == "oblong" else 0
        b += brow(cx+10, cx+62+ext, y, arch, pos, drop, th, ang, 1)
        b += f'<g transform="translate({2*cx},0) scale(-1,1)">' + brow(cx+10, cx+62+ext, y, arch, pos, drop, th, ang, 1) + '</g>'
        ey = top + L*0.42
        b += f'<path d="M{cx-48},{ey} q16,-8 30,0 q-15,7 -30,0Z M{cx+48},{ey} q-16,-8 -30,0 q15,7 30,0Z" fill="#fff" stroke="{INK}" stroke-width="1.5"/>'
        b += f'<path d="M{cx-4},{top+L*0.44} L{cx-9},{top+L*0.6} q9,5 18,0 L{cx+4},{top+L*0.44}" fill="none" stroke="#c98f7c" stroke-width="2"/>'
        b += f'<path d="M{cx-20},{top+L*0.72} q10,-6 20,-2 q10,-4 20,2 q-20,10 -40,0Z" fill="#c2405d"/>'
        ty = 120 + row*400 + 300
        b += t(cx, ty, ar, 26, "bold") + f'<text x="{cx}" y="{ty+22}" text-anchor="middle" font-size="16" fill="#7a6660">{en}</text>'
        b += t(cx, ty+46, BROW_NOTE[key], 16)
    b += t(500, 935, "ابدئي دائماً بقاعدة الخطوط الثلاثة، ثم عدّلي القوس بحسب شكل وجهك", 18, fill="#2f7a8a")
    return page(1000, 970, "شكل الحاجب حسب شكل الوجه", b, "الحاجب إطار العين، وقوسه يغيّر إحساس الوجه كله")

# ---------- eyeshadow ----------
def geom(kind):
    h, tilt = 52, 0
    if kind == "round": h = 70
    if kind == "monolid": h = 44
    if kind == "upturned": tilt = -14
    if kind == "downturned": tilt = 14
    return h, tilt

def blob(x, y, rx, ry, rot, c, op=.9):
    return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx}" ry="{ry}" transform="rotate({rot} {x:.1f} {y:.1f})" fill="{c}" opacity="{op}" filter="url(#soft)"/>'

STD = lambda h: [(5, -1.55*h, 72, 12, 0, LIGHT), (12, -0.95*h, 74, 14, -5, CREASE), (3, -0.45*h, 68, 22, 0, LID),
                 (62, -0.55*h, 26, 22, -35, DEEP), (-72, -0.08*h, 9, 9, 0, LIGHT)]
SHADOW = {
    "almond": STD,
    "round": lambda h: STD(h) + [(92, -0.35*h, 30, 12, -12, DEEP), (68, 0.62*h, 26, 6, -8, DEEP)],
    "hooded": lambda h: [(5, -1.75*h, 70, 11, 0, LIGHT), (15, -1.3*h, 82, 16, -5, CREASE), (70, -0.95*h, 28, 22, -30, DEEP),
                         (0, -0.45*h, 60, 16, 0, LIGHT), (-72, -0.08*h, 9, 9, 0, LIGHT)],
    "monolid": lambda h: [(5, -1.45*h, 72, 15, 0, LIGHT), (5, -0.85*h, 76, 17, 0, CREASE), (5, -0.38*h, 74, 13, 0, DEEP)],
    "upturned": lambda h: STD(h) + [(55, 0.62*h, 32, 7, -16, DEEP)],
    "downturned": lambda h: [(5, -1.55*h, 72, 12, 0, LIGHT), (5, -0.95*h, 70, 14, -8, CREASE), (3, -0.45*h, 66, 22, 0, LID),
                             (78, -0.85*h, 32, 15, -40, DEEP), (-72, -0.08*h, 9, 9, 0, LIGHT)],
}
SHADOW_NOTE = {
    "almond": "الخريطة الأساسية تناسبها كما هي", "round": "مدّي اللون الغامق أفقياً نحو الخارج لتطيلي العين",
    "hooded": "اللون الانتقالي فوق الثنية ليظهر والعين مفتوحة", "monolid": "تدرّج: الأغمق عند الرموش ثم الأفتح إلى الأعلى",
    "upturned": "لون غامق على ثلث الجفن السفلي الخارجي للتوازن", "downturned": "ارفعي اللون الغامق فوق الزاوية الخارجية",
}

def shadow_map():
    cx, cy = 450, 330
    h = 80
    b = DEFS + f'<rect x="150" y="110" width="600" height="390" rx="40" fill="{SKIN}"/>'
    for dx, dy, rx, ry, rot, c in [(8, -1.55*h, 110, 18, 0, LIGHT), (18, -0.95*h, 115, 20, -5, CREASE), (4, -0.45*h, 105, 34, 0, LID),
                                   (95, -0.55*h, 40, 34, -35, DEEP), (-112, -0.06*h, 14, 14, 0, LIGHT), (90, 0.62*h, 40, 8, -8, CREASE)]:
        b += blob(cx+dx, cy+dy, rx, ry, rot, c)
    w = 230; x0, x1 = cx-w/2, cx+w/2
    top = f"M{x0},{cy} C{x0+w*0.3},{cy-h} {x0+w*0.7},{cy-h} {x1},{cy}"
    b += f'<path d="{top} C{x0+w*0.7},{cy+h*0.6} {x0+w*0.3},{cy+h*0.6} {x0},{cy}Z" fill="#fff" stroke="{INK}" stroke-width="3"/>'
    b += f'<circle cx="{cx}" cy="{cy-8}" r="33" fill="#6b4a2f"/><circle cx="{cx}" cy="{cy-8}" r="13" fill="#1b1210"/>'
    b += f'<path d="{top}" fill="none" stroke="#1b1210" stroke-width="6"/>'
    b += f'<path d="M{x0-50},{cy-h*2.05} C{x0+w*0.3},{cy-h*2.7} {x0+w*0.8},{cy-h*2.6} {x1+50},{cy-h*1.9}" fill="none" stroke="#4f3026" stroke-width="14" stroke-linecap="round"/>'
    b += label(cx+60, cy-1.55*h, 790, 150, "عظم الحاجب: فاتح", "Brow bone: light", "R")
    b += label(cx+120, cy-0.95*h, 790, 230, "الثنية: لون انتقالي", "Crease: transition", "R")
    b += label(cx+95, cy-0.5*h, 790, 310, "الزاوية V: الأغمق", "Outer V: deepest", "R")
    b += label(cx+90, cy+0.62*h, 790, 400, "أسفل العين: خفيف", "Lower lash line: soft", "R")
    b += label(cx-30, cy-0.45*h, 110, 230, "الجفن: الأساسي", "Mobile lid: main shade", "L")
    b += label(cx-112, cy-0.06*h, 110, 330, "المُوق: فاتح", "Inner corner: light", "L")
    b += t(450, 545, "الترتيب: الانتقالي في الثنية أولاً، ثم الجفن، ثم الزاوية الخارجية، ثم الإضاءة، والدمج بعد كل لون", 17, fill="#2f7a8a")
    return page(1100, 580, "خريطة ظلال العيون الأساسية", f'<g transform="translate(100,0)">{b}</g>')

def eye_grid(title, sub, painter, notes, legend):
    b = DEFS
    for i, (k, ar, en, _) in enumerate(EYES):
        col, row = i % 3, i // 3
        cx, cy = 175 + col*325, 300 + row*340
        b += f'<rect x="{cx-150}" y="{cy-200}" width="300" height="320" rx="24" fill="{SKIN}" opacity=".7"/>'
        b += painter(k, cx, cy, "under")
        b += eye_shape(cx, cy, k)
        b += painter(k, cx, cy, "over")
        b += t(cx, cy+72, ar, 25, "bold") + f'<text x="{cx}" y="{cy+92}" text-anchor="middle" font-size="15" fill="#7a6660">{en}</text>'
        b += t(cx, cy+113, notes[k], 14)
    for n, (c, lab) in enumerate(legend):
        x = 880 - n*215
        b += f'<rect x="{x}" y="777" width="40" height="20" rx="10" fill="{c}" stroke="#c9b8b0"/>' + t(x-10, 793, lab, 17, anchor="start")
    return page(1000, 820, title, b, sub)

def shadow_painter(k, cx, cy, layer):
    if layer != "under": return ""
    h, tilt = geom(k)
    return "".join(blob(cx+dx, cy+dy + (tilt*dx/150 if dx > 0 else 0), rx, ry, rot, c) for dx, dy, rx, ry, rot, c in SHADOW[k](h))

def shadows_grid():
    return eye_grid("ظلال العيون حسب شكل العين", "الخريطة الأساسية واحدة، وتتغير المواضع قليلاً بحسب شكل العين", shadow_painter, SHADOW_NOTE,
                    [(LIGHT, "فاتح"), (LID, "أساسي"), (CREASE, "انتقالي"), (DEEP, "غامق")])

# ---------- eyeliner ----------
LINER = {  # (thickness at outer end, wing dx, wing dy, start of wing as fraction, lower outer third)
    "almond": (6, 26, 14, 0.75, 0), "round": (7, 38, 8, 0.6, 0), "hooded": (4, 22, 16, 0.8, 0),
    "monolid": (9, 24, 12, 0.6, 0), "upturned": (4, 10, 4, 0.85, 1), "downturned": (6, 30, 22, 0.65, 0),
}
LINER_NOTE = {
    "almond": "جناح كلاسيكي رفيع يناسبها", "round": "خط يزداد سُمكاً نحو الخارج بجناح أفقي يطيل العين",
    "hooded": "ارسمي والعين مفتوحة، بخط رفيع يتبع الطية", "monolid": "خط أعرض ليظهر والعين مفتوحة",
    "upturned": "خط رفيع، ولمسة على الثلث السفلي الخارجي", "downturned": "جناح مرفوع يبدأ قبل الزاوية الخارجية",
}

def liner_painter(k, cx, cy, layer):
    if layer != "over": return ""
    h, tilt = geom(k)
    th, wx, wy, start, lower = LINER[k]
    w = 150; x0, x1 = cx-w/2, cx+w/2; y1 = cy+tilt
    s = f'<path d="M{x0+8},{cy-3} C{x0+w*0.3},{cy-h} {x0+w*0.7},{cy-h} {x1},{y1}" fill="none" stroke="#111" stroke-width="{max(3, th-2)}" stroke-linecap="round"/>'
    def P(u, pts):
        (ax, ay), (bx, by), (cx_, cy_), (dx, dy) = pts
        m = 1 - u
        return (m**3*ax + 3*m*m*u*bx + 3*m*u*u*cx_ + u**3*dx, m**3*ay + 3*m*m*u*by + 3*m*u*u*cy_ + u**3*dy)
    topc = [(x0, cy), (x0+w*0.3, cy-h), (x0+w*0.7, cy-h), (x1, y1)]
    sx, sy = P(start, topc)
    s += f'<path d="M{sx:.1f},{sy-th/2:.1f} Q{x1-4},{y1-th-2} {x1+wx},{y1-wy} Q{x1+wx*0.3},{y1-wy*0.2} {x1},{y1+1} Q{(sx+x1)/2:.1f},{(sy+y1)/2:.1f} {sx:.1f},{sy+th/2:.1f}Z" fill="#111"/>'
    if lower:
        botc = [(x1, y1), (x0+w*0.7, cy+h*0.6), (x0+w*0.3, cy+h*0.6), (x0, cy)]
        pts = " ".join(f"{a:.1f},{b_:.1f}" for a, b_ in (P(u/10*0.4, botc) for u in range(11)))
        s += f'<polyline points="{pts}" fill="none" stroke="#111" stroke-width="6" stroke-linecap="round"/>'
    return s

def liners_grid():
    return eye_grid("الآيلاينر حسب شكل العين", "ارسمي الجناح في اتجاه امتداد الجفن السفلي نحو طرف الحاجب", liner_painter, LINER_NOTE,
                    [("#111", "خط الآيلاينر")])

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    for name, fn in [("brow-shapes", brows_grid), ("eyeshadow-map", shadow_map), ("eyeshadow-shapes", shadows_grid), ("eyeliner-shapes", liners_grid)]:
        (out / f"{name}.svg").write_text(fn(), encoding="utf-8"); print("wrote", name)
