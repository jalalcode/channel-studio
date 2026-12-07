"""Draws the unit-4 diagrams of the makeup course: contour and highlight by face
shape, blush by face shape, light and shadow, highlight points, the '3' contour."""
import sys, pathlib
from make_face_diagrams import FONT, INK, ACC, SKIN, label
from make_shape_diagrams import SHAPES, face, smooth, page

CONT, HIGH, BLUSH = "#6e3f26", "#fffdf3", "#e2566f"
TAN = "#e3b48f"   # medium skin so light and shadow both show

# zones: (x as fraction of half cheek width, y as fraction of length, rx, ry, rotation); x=0 means centred
CONTOUR = {
    "oval":    [(0.62, 0.58, 32, 9, -20), (0.86, 0.28, 10, 22, 10)],
    "round":   [(0.60, 0.61, 36, 9, -35), (0.84, 0.25, 12, 30, 0), (0.80, 0.79, 10, 26, 25)],
    "square":  [(0.88, 0.12, 18, 15, 40), (0.62, 0.58, 30, 9, -20), (0.86, 0.82, 18, 16, -40)],
    "heart":   [(0.86, 0.20, 14, 34, 0), (0.60, 0.58, 26, 8, -20), (0, 0.975, 16, 6, 0)],
    "oblong":  [(0, 0.035, 70, 11, 0), (0, 0.975, 30, 7, 0), (0.62, 0.57, 30, 8, -8)],
    "diamond": [(0.92, 0.48, 10, 26, 0), (0.40, 0.90, 18, 7, -30)],
}
HIGHLIGHT = {
    "oval":    [(0, 0.20, 22, 13, 0), (0, 0.49, 5, 22, 0), (0.55, 0.45, 26, 7, -15), (0, 0.90, 12, 7, 0)],
    "round":   [(0, 0.18, 13, 24, 0), (0, 0.49, 5, 24, 0), (0, 0.90, 10, 9, 0)],
    "square":  [(0, 0.20, 22, 15, 0), (0, 0.49, 5, 22, 0), (0.55, 0.45, 24, 7, -15), (0, 0.90, 14, 8, 0)],
    "heart":   [(0, 0.22, 12, 10, 0), (0, 0.49, 5, 20, 0), (0.36, 0.48, 18, 8, -10), (0.45, 0.80, 16, 8, -20)],
    "oblong":  [(0.55, 0.45, 32, 7, -5), (0, 0.45, 5, 13, 0)],
    "diamond": [(0, 0.20, 30, 16, 0), (0, 0.49, 5, 22, 0), (0, 0.90, 15, 8, 0)],
}
BLUSHES = {
    "oval":    [(0.48, 0.55, 26, 14, -20)],
    "round":   [(0.58, 0.50, 32, 10, -30)],
    "square":  [(0.45, 0.56, 22, 18, 0)],
    "heart":   [(0.45, 0.60, 26, 12, -5)],
    "oblong":  [(0.55, 0.56, 36, 10, 0)],
    "diamond": [(0.40, 0.56, 22, 14, -10)],
}
CONTOUR_NOTE = {
    "oval": "ظل خفيف تحت الوجنتين فقط", "round": "ظل مائل على الجانبين يطيل الوجه",
    "square": "ظل على زوايا الجبهة والفك يليّنها", "heart": "ظل على جانبي الجبهة يوازن الفك الضيق",
    "oblong": "ظل أفقي على منبت الشعر والذقن يقصّر الوجه", "diamond": "ظل على أعرض نقطة في الوجنتين",
}
BLUSH_NOTE = {
    "oval": "على التفاحة، ممتد قليلاً نحو الصدغ", "round": "فوق التفاحة، مائل نحو الصدغ",
    "square": "دائري على التفاحة يليّن الزوايا", "heart": "على التفاحة، منخفض وأفقي قليلاً",
    "oblong": "أفقي من التفاحة نحو الأذن", "diamond": "في وسط الخد، بعيداً عن أعرض نقطة",
}

DEFS = '''<defs><filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter></defs>'''

def features(cx, top, L):
    y = lambda f: top + L*f
    return (f'<path d="M{cx-48},{y(.33)} q20,-9 38,-2 M{cx+48},{y(.33)} q-20,-9 -38,-2" stroke="#5a3b2e" stroke-width="5" fill="none" stroke-linecap="round"/>'
            f'<path d="M{cx-45},{y(.40)} q16,-8 30,0 q-15,7 -30,0Z M{cx+45},{y(.40)} q-16,-8 -30,0 q15,7 30,0Z" fill="#fff" stroke="{INK}" stroke-width="1.5"/>'
            f'<path d="M{cx-4},{y(.42)} L{cx-9},{y(.6)} q9,5 18,0 L{cx+4},{y(.42)}" fill="none" stroke="#c98f7c" stroke-width="2"/>'
            f'<path d="M{cx-20},{y(.72)} q10,-6 20,-2 q10,-4 20,2 q-20,10 -40,0Z" fill="#c2405d"/>')

def zones(cx, top, L, C, spec, color, op):
    out = ""
    for x, yf, rx, ry, rot in spec:
        y = top + L*yf
        sides = [(cx, rot)] if x == 0 else [(cx + x*C/2, rot), (cx - x*C/2, -rot)]
        for px, r in sides:
            out += f'<ellipse cx="{px:.1f}" cy="{y:.1f}" rx="{rx}" ry="{ry}" transform="rotate({r} {px:.1f} {y:.1f})" fill="{color}" opacity="{op}" filter="url(#soft)"/>'
    return out

def grid(title, sub, layers, notes, legend):
    b = DEFS
    for i, (key, ar, en, (F, C, J, chin, L, sharp), _) in enumerate(SHAPES):
        col, row = i % 3, i // 3
        cx, top = 180 + col*320, 120 + row*400 + (270-L)/2
        path = smooth(face(cx, top, F, C, J, chin, L, sharp))
        b += f'<clipPath id="c{key}"><path d="{path}"/></clipPath>'
        b += f'<path d="{path}" fill="{TAN}"/>'
        b += f'<g clip-path="url(#c{key})">' + "".join(zones(cx, top, L, C, spec[key], c, op) for spec, c, op in layers) + '</g>'
        b += features(cx, top, L)
        b += f'<path d="{path}" fill="none" stroke="#c98f7c" stroke-width="3"/>'
        ty = 120 + row*400 + 300
        b += f'<text x="{cx}" y="{ty}" text-anchor="middle" font-size="26" font-weight="bold" fill="{INK}" direction="rtl">{ar}</text>'
        b += f'<text x="{cx}" y="{ty+22}" text-anchor="middle" font-size="16" fill="#7a6660">{en}</text>'
        b += f'<text x="{cx}" y="{ty+46}" text-anchor="middle" font-size="16" fill="{INK}" direction="rtl">{notes[key]}</text>'
    for k, (c, op, t) in enumerate(legend):
        x = 800 - k*260
        b += f'<rect x="{x}" y="920" width="44" height="22" rx="11" fill="{c}" opacity="{op}" stroke="#c9b8b0"/>'
        b += f'<text x="{x-10}" y="937" text-anchor="start" font-size="19" fill="{INK}" direction="rtl">{t}</text>'
    return page(1000, 970, title, b, sub)

def contour_grid():
    return grid("الكونتور والإضاءة حسب شكل الوجه", "الظل يُبعد ويُصغّر، والضوء يُقرّب ويُبرز: الهدف وجه متوازن",
                [(CONTOUR, CONT, .75), (HIGHLIGHT, HIGH, 1)], CONTOUR_NOTE,
                [(CONT, .75, "كونتور (ظل مطفي)"), (HIGH, 1, "إضاءة (هايلايتر)")])

def blush_grid():
    return grid("موضع البلاشر حسب شكل الوجه", "ابتسمي لتظهر التفاحة، ثم ادمجي اللون في الاتجاه المبيّن",
                [(BLUSHES, BLUSH, .7)], BLUSH_NOTE, [(BLUSH, .7, "البلاشر (أحمر الخدود)")])

def light_shadow():
    b = DEFS + '''<defs><radialGradient id="sph" cx="38%" cy="35%" r="70%"><stop offset="0" stop-color="#fff7ec"/><stop offset=".45" stop-color="#e9c2a8"/><stop offset="1" stop-color="#9c6b55"/></radialGradient></defs>'''
    b += f'<circle cx="230" cy="290" r="130" fill="#e9c2a8"/>'
    b += f'<text x="230" y="470" text-anchor="middle" font-size="22" font-weight="bold" fill="{INK}" direction="rtl">دون ضوء وظل: يبدو مسطحاً</text>'
    b += f'<circle cx="570" cy="290" r="130" fill="url(#sph)"/>'
    b += f'<text x="570" y="470" text-anchor="middle" font-size="22" font-weight="bold" fill="{INK}" direction="rtl">مع الضوء والظل: يبدو بارزاً</text>'
    b += label(520, 240, 380, 140, "الضوء يُقرّب", "Light brings forward", "L")
    b += label(650, 370, 790, 420, "الظل يُبعد", "Shadow pushes back", "R")
    rows = [("الضوء (Highlight)", "لون أفتح من البشرة، لامع أو ساتان، على أعلى نقاط العظام"),
            ("الظل (Contour)", "لون أغمق بدرجتين، مطفي ومائل إلى البرودة، في التجاويف"),
            ("البرونزر (Bronzer)", "لون دافئ يحاكي أثر الشمس، وليس بديلاً عن الكونتور")]
    for k, (h, t) in enumerate(rows):
        b += f'<text x="760" y="{535+k*32}" text-anchor="start" font-size="19" fill="{INK}" direction="rtl"><tspan font-weight="bold">{h}:</tspan> {t}</text>'
    return page(1000, 650, "مبدأ الضوء والظل", f'<g transform="translate(100,0)">{b}</g>')

def points():
    cx, top, L = 400, 100, 440
    pts = face(cx, top, 260, 290, 210, 70, L, 0)
    path = smooth(pts)
    b = DEFS + f'<clipPath id="cp"><path d="{path}"/></clipPath><path d="{path}" fill="{TAN}"/>'
    spec = [(0, 0.20, 26, 14, 0), (0, 0.48, 6, 30, 0), (0.55, 0.45, 32, 8, -15), (0, 0.90, 14, 8, 0),
            (0, 0.685, 9, 4, 0), (0.40, 0.355, 24, 5, 8), (0.10, 0.40, 6, 6, 0)]
    b += '<g clip-path="url(#cp)">' + zones(cx, top, L, 290, spec, HIGH, 1) + '</g>' + features(cx, top, L)
    b += f'<path d="{path}" fill="none" stroke="#c98f7c" stroke-width="3"/>'
    y = lambda f: top + L*f
    b += label(cx, y(.20), 110, 120, "وسط الجبهة", "Centre of forehead", "L")
    b += label(cx - .40*145, y(.355), 110, 200, "تحت قوس الحاجب", "Brow bone", "L")
    b += label(cx - .10*145, y(.40), 110, 280, "الموق", "Inner corner", "L")
    b += label(cx - .55*145, y(.45), 110, 360, "أعلى عظم الوجنة", "Top of cheekbone", "L")
    b += label(cx, y(.48), 690, 230, "جسر الأنف", "Nasal bridge", "R")
    b += label(cx, y(.685), 690, 390, "فوق قوس كيوبيد", "Above the Cupid's bow", "R")
    b += label(cx, y(.90), 690, 480, "وسط الذقن", "Centre of chin", "R")
    b += f'<text x="400" y="590" text-anchor="middle" font-size="17" fill="#2f7a8a" direction="rtl">قاعدة: الضوء على النقاط العالية التي تلمسها أشعة الشمس، وبكمية قليلة</text>'
    return page(1000, 620, "نقاط الإضاءة السبع", f'<g transform="translate(100,0)">{b}</g>')

def three():
    cx, top, L = 400, 100, 440
    path = smooth(face(cx, top, 260, 290, 210, 70, L, 0))
    y = lambda f: top + L*f
    b = DEFS + f'<path d="{path}" fill="{SKIN}" stroke="#c98f7c" stroke-width="3"/>' + features(cx, top, L)
    p3 = (f"M{cx+95},{y(.08)} C{cx+140},{y(.15)} {cx+140},{y(.30)} {cx+118},{y(.40)} "
          f"C{cx+100},{y(.47)} {cx+50},{y(.55)} {cx+40},{y(.6)} "
          f"C{cx+80},{y(.62)} {cx+130},{y(.66)} {cx+118},{y(.78)} C{cx+105},{y(.88)} {cx+60},{y(.95)} {cx+30},{y(.98)}")
    b += f'<path d="{p3}" fill="none" stroke="{CONT}" stroke-width="22" opacity=".35" stroke-linecap="round" filter="url(#soft)"/>'
    b += f'<path d="{p3}" fill="none" stroke="{CONT}" stroke-width="3" stroke-dasharray="8 6"/>'
    steps = [(cx+128, y(.2), "1", "الصدغ", "Temple"), (cx+80, y(.52), "2", "تحت عظم الوجنة", "Under the cheekbone"),
             (cx+112, y(.82), "3", "على خط الفك", "Along the jawline")]
    for k, (px, py, n, ar, en) in enumerate(steps):
        b += f'<circle cx="{px}" cy="{py}" r="15" fill="{ACC}"/><text x="{px}" y="{py+6}" text-anchor="middle" font-size="17" fill="#fff" font-weight="bold">{n}</text>'
        b += f'<line x1="{px+15}" y1="{py}" x2="680" y2="{140+k*150}" stroke="{ACC}" stroke-width="1.4"/>'
        b += f'<text x="690" y="{140+k*150}" text-anchor="end" font-size="21" font-weight="bold" fill="{INK}" direction="rtl">{n}. {ar}</text>'
        b += f'<text x="690" y="{162+k*150}" text-anchor="start" font-size="15" fill="#7a6660">{en}</text>'
    for k, t in enumerate(["ارسمي شكل الرقم 3", "على جانب من الوجه،", "ومعكوسه على الجانب الآخر،", "ودائماً من الأذن نحو الوجه"]):
        b += f'<text x="130" y="{270+k*28}" text-anchor="middle" font-size="18" fill="{INK}" direction="rtl">{t}</text>'
    b += f'<text x="500" y="590" text-anchor="middle" font-size="17" fill="#2f7a8a" direction="rtl">ثم ادمجي إلى الأعلى والخارج حتى لا يبقى خط واضح</text>'
    return page(1000, 620, "طريقة الرقم 3 للكونتور", b)

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    for name, fn in [("contour-shapes", contour_grid), ("blush-shapes", blush_grid), ("light-shadow", light_shadow),
                     ("highlight-points", points), ("contour-3", three)]:
        (out / f"{name}.svg").write_text(fn(), encoding="utf-8"); print("wrote", name)
