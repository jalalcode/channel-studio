"""Draws the unit-3 diagrams of the makeup course: skin prep steps, foundation
shade test, colour correcting, concealer placement, tool care and shelf life."""
import sys, math, pathlib
from make_face_diagrams import INK, ACC, SKIN, label
from make_shape_diagrams import face, smooth, page
from make_contour_diagrams import DEFS, features, zones, TAN

def t(x, y, s, size=18, w="normal", fill=INK, anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{w}" fill="{fill}" direction="rtl">{s}</text>'

def prep():
    steps = [("1", "التنظيف", "Cleanse", "غسول لطيف وماء فاتر", "#9fd3e0"),
             ("2", "الترطيب", "Moisturize", "مرطب يناسب نوع بشرتك", "#bfe3c0"),
             ("3", "واقي الشمس", "Sunscreen", "واسع الطيف SPF 30 أو أكثر، نهاراً", "#ffe39a"),
             ("4", "البرايمر (اختياري)", "Primer", "يملأ المسام أو يضبط اللمعان", "#f3c3d2")]
    b = ""
    for k, (n, ar, en, note, c) in enumerate(steps):
        cx = 860 - k*240
        b += f'<circle cx="{cx}" cy="230" r="80" fill="{c}"/>'
        b += t(cx, 252, n, 64, "bold", "#fff")
        b += t(cx, 360, ar, 26, "bold")
        b += f'<text x="{cx}" y="384" text-anchor="middle" font-size="16" fill="#7a6660">{en}</text>'
        b += t(cx, 412, note, 16)
        if k < 3:
            b += f'<path d="M{cx-95},230 L{cx-145},230 M{cx-133},218 L{cx-145},230 L{cx-133},242" stroke="{ACC}" stroke-width="4" fill="none"/>'
    b += t(500, 480, "انتظري دقيقتين بين الترطيب وكريم الأساس حتى يمتص الجلد المرطب", 18, fill="#2f7a8a")
    b += t(500, 510, "المكياج الذي يحتوي SPF لا يغني غالباً عن واقي الشمس المستقل", 18, fill="#2f7a8a")
    return page(1000, 550, "تحضير البشرة: أربع خطوات قبل المكياج", b)

def match():
    cx, top, L = 520, 100, 420
    path = smooth(face(cx, top, 250, 280, 200, 70, L, 0))
    b = DEFS + f'<path d="{path}" fill="{TAN}" stroke="#c98f7c" stroke-width="3"/>' + features(cx, top, L)
    b += f'<path d="M{cx-60},{top+L} L{cx-65},{top+L+70} M{cx+60},{top+L} L{cx+65},{top+L+70}" stroke="#c98f7c" stroke-width="3"/>'
    sw = [("#f0cdb0", "أفتح: تظهر كخط فاتح"), ("#e2b28d", "مناسبة: تختفي في البشرة"), ("#c48a62", "أغمق: تظهر كخط داكن")]
    for k, (c, lab) in enumerate(sw):
        x = cx + 40 + k*28
        y0 = top + L*0.72 + k*12
        b += f'<rect x="{x}" y="{y0}" width="18" height="70" rx="9" fill="{c}" transform="rotate(-22 {x} {y0})" opacity=".95"/>'
        b += f'<line x1="{x+10}" y1="{y0+30}" x2="680" y2="{165+k*90}" stroke="{ACC}" stroke-width="1.4"/>'
        b += f'<rect x="950" y="{150+k*90}" width="30" height="30" rx="6" fill="{c}" stroke="#7a6660"/>'
        b += t(938, 172+k*90, lab, 19, "bold", anchor="start")
    b += t(260, 230, "ضعي ثلاث درجات", 19)
    b += t(260, 258, "على خط الفك،", 19)
    b += t(260, 286, "وانتظري دقائق،", 19)
    b += t(260, 314, "ثم انظري في ضوء النهار:", 19)
    b += t(260, 342, "الدرجة التي تختفي هي درجتك", 19, "bold", ACC)
    b += t(500, 615, "خط الفك يجمع لون الوجه ولون العنق، لذلك نختبر عليه لا على اليد", 17, fill="#2f7a8a")
    return page(1000, 650, "اختبار خط الفك لاختيار كريم الأساس", b)

def correct():
    hues = [("أحمر", "#d9443f"), ("برتقالي", "#f08a3c"), ("أصفر", "#f2cf3b"), ("أخضر", "#5fb36a"), ("أزرق", "#4a79c9"), ("بنفسجي", "#8a5bc2")]
    cx, cy, R = 280, 330, 170
    b = ""
    for k, (name, c) in enumerate(hues):
        a0, a1 = math.radians(k*60 - 120), math.radians(k*60 - 60)
        x0, y0, x1, y1 = cx + R*math.cos(a0), cy + R*math.sin(a0), cx + R*math.cos(a1), cy + R*math.sin(a1)
        b += f'<path d="M{cx},{cy} L{x0:.1f},{y0:.1f} A{R},{R} 0 0 1 {x1:.1f},{y1:.1f}Z" fill="{c}" stroke="#fff" stroke-width="3"/>'
        am = math.radians(k*60 - 90)
        b += t(cx + R*0.66*math.cos(am), cy + R*0.66*math.sin(am) + 7, name, 20, "bold", "#fff")
    b += f'<circle cx="{cx}" cy="{cy}" r="46" fill="#fffaf6"/>' + t(cx, cy-4, "الألوان", 16) + t(cx, cy+18, "المتقابلة", 16)
    b += t(cx, 560, "كل لون يلغي اللون المقابل له في الدائرة", 18, fill="#2f7a8a")
    rows = [("#a7d39b", "أخضر", "يلغي الاحمرار", "حبوب، احمرار حول الأنف"),
            ("#f6b08a", "خوخي / برتقالي", "يلغي الأزرق والبنفسجي", "الهالات الداكنة تحت العين"),
            ("#c9b3e6", "بنفسجي فاتح", "يلغي الاصفرار", "البشرة الباهتة"),
            ("#f3e38f", "أصفر", "يخفف البنفسجي الخفيف", "عروق وظلال خفيفة")]
    b += t(945, 130, "المصحِّح · ماذا يلغي · أين يُستعمل", 19, "bold", anchor="start")
    for k, (c, name, does, where) in enumerate(rows):
        y = 175 + k*90
        b += f'<rect x="900" y="{y}" width="46" height="46" rx="10" fill="{c}" stroke="#7a6660"/>'
        b += t(885, y+18, f"{name}: {does}", 19, "bold", anchor="start")
        b += t(885, y+42, where, 16, fill="#7a6660", anchor="start")
    b += t(700, 545, "طبقة رقيقة جداً، ثم الكونسيلر أو كريم الأساس فوقها", 17, fill="#2f7a8a")
    return page(1000, 600, "تصحيح الألوان (Color correcting)", b)

def concealer():
    cx, top, L = 400, 100, 440
    path = smooth(face(cx, top, 260, 290, 210, 70, L, 0))
    spec = [(0.17, 0.45, 30, 10, 12), (0.08, 0.55, 7, 14, 0), (0.17, 0.725, 7, 6, 0)]
    b = DEFS + f'<clipPath id="cc"><path d="{path}"/></clipPath><path d="{path}" fill="{TAN}"/>'
    b += '<g clip-path="url(#cc)">' + zones(cx, top, L, 290, spec, "#f7dcc0", 1) + '</g>' + features(cx, top, L)
    b += f'<circle cx="{cx+60}" cy="{top+L*0.82}" r="5" fill="#c0504d"/><circle cx="{cx+60}" cy="{top+L*0.82}" r="11" fill="#f7dcc0" opacity=".6"/>'
    b += f'<path d="{path}" fill="none" stroke="#c98f7c" stroke-width="3"/>'
    y = lambda f: top + L*f
    b += label(cx - .17*145, y(.445), 110, 170, "تحت العين", "Under-eye, inner corner", "L")
    b += label(cx - .08*145, y(.55), 110, 290, "جانبا الأنف", "Sides of the nose", "L")
    b += label(cx - .17*145, y(.725), 110, 400, "زاويتا الفم", "Mouth corners", "L")
    b += label(cx + 60, y(.82), 690, 430, "على البقعة", "Spot: dot and tap", "R")
    for k, s in enumerate(["الكونسيلر لما يحتاج فقط، لا للوجه كله", "تحت العين: أفتح بدرجة واحدة على الأكثر", "على البقع: بدرجة البشرة نفسها", "انقري بالإصبع أو الإسفنجة، ولا تمسحي"]):
        b += t(890, 170 + k*36, f"• {s}", 17, anchor="start")
    return page(1000, 600, "أين يوضع الكونسيلر؟", f'<g transform="translate(100,0)">{b}</g>')

def tools():
    items = [("فرشاة كريم الأساس والكونسيلر", "أسبوعياً"), ("الإسفنجة", "بعد كل استعمال، وغسل عميق أسبوعياً"),
             ("فرش البودرة والبلاشر", "كل أسبوع إلى أسبوعين"), ("فرش ظلال العيون", "كل أسبوع إلى أسبوعين")]
    b = t(500, 120, "متى تغسلين أدواتك؟", 24, "bold", ACC)
    for k, (tool, when) in enumerate(items):
        y = 160 + k*62
        b += f'<rect x="120" y="{y}" width="760" height="50" rx="12" fill="{SKIN}" opacity=".7"/>'
        b += t(860, y+32, tool, 20, "bold", anchor="start") + t(140, y+32, when, 19, fill="#2f7a8a", anchor="end")
    b += t(500, 445, "صلاحية المنتجات بعد الفتح", 24, "bold", ACC)
    b += f'<g transform="translate(820,470)"><path d="M10,30 L70,30 L64,95 L16,95Z" fill="#fff" stroke="{INK}" stroke-width="3"/><path d="M14,30 L22,12 L58,12 L66,30" fill="#fff" stroke="{INK}" stroke-width="3"/><text x="40" y="74" text-anchor="middle" font-size="19" font-weight="bold" fill="{INK}">12M</text></g>'
    b += t(790, 505, "رمز العلبة المفتوحة", 19, "bold", anchor="start")
    b += t(790, 532, "12M تعني: صالح 12 شهراً بعد فتحه", 17, anchor="start")
    rows = [("الماسكارا", "2 إلى 4 أشهر بعد الشراء، وتُرمى إذا جفت"),
            ("المنتجات السائلة والكريمية", "اتبعي رمز العلبة، وارميها إذا تغير اللون أو الرائحة"),
            ("بعد التهاب العين", "ارمي كل مكياج العين الذي استعملته")]
    for k, (h, s) in enumerate(rows):
        b += t(900, 600 + k*34, f"{h}: {s}", 18, anchor="start").replace(f">{h}:", f"><tspan font-weight='bold'>{h}:</tspan>")
    return page(1000, 720, "نظافة الأدوات وصلاحية المنتجات", b)

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    for name, fn in [("prep-steps", prep), ("foundation-match", match), ("color-correct", correct),
                     ("concealer-placement", concealer), ("tools-care", tools)]:
        (out / f"{name}.svg").write_text(fn(), encoding="utf-8"); print("wrote", name)
