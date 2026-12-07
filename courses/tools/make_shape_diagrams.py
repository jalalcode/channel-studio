"""Draws the unit-2 diagrams of the makeup course: face shapes, face measuring,
eye shapes, lip shapes and undertone tests (SVG, Arabic + English labels)."""
import sys, pathlib
from make_face_diagrams import FONT, INK, ACC, SKIN, label

def page(w, h, title, body, sub=""):
    s = f'<text x="{w/2}" y="78" text-anchor="middle" font-size="18" fill="#7a6660" direction="rtl">{sub}</text>' if sub else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">
<rect width="{w}" height="{h}" fill="#fffaf6"/>
<text x="{w/2}" y="46" text-anchor="middle" font-size="32" font-weight="bold" fill="{ACC}" direction="rtl">{title}</text>{s}
{body}
<text x="16" y="{h-12}" text-anchor="end" font-size="13" fill="#9b8b85" direction="rtl">سيدة الجمال · رسم توضيحي</text>
</svg>'''

def smooth(pts):
    """Closed Catmull-Rom spline through pts, as an SVG path."""
    n = len(pts); d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(n):
        p0, p1, p2, p3 = pts[i-1], pts[i], pts[(i+1) % n], pts[(i+2) % n]
        c1 = (p1[0] + (p2[0]-p0[0])/6, p1[1] + (p2[1]-p0[1])/6)
        c2 = (p2[0] - (p3[0]-p1[0])/6, p2[1] - (p3[1]-p1[1])/6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d + "Z"

# forehead, cheekbones, jaw widths, chin width, length, jaw sharpness
SHAPES = [
    ("oval", "بيضاوي", "Oval", (150, 168, 118, 42, 232, 0), "الطول أكبر من العرض، والفك أضيق من الجبهة بقليل، ومنحنيات ناعمة"),
    ("round", "دائري", "Round", (158, 188, 150, 78, 196, 0), "الطول قريب من العرض، والوجنتان أعرض جزء، والفك ناعم"),
    ("square", "مربع", "Square", (172, 176, 172, 100, 204, 1), "الجبهة والوجنتان والفك متقاربة، والفك زاوي واضح"),
    ("heart", "قلب", "Heart", (184, 172, 104, 22, 222, 0), "الجبهة أعرض جزء، والفك ضيق، والذقن مدبب"),
    ("oblong", "مستطيل (طويل)", "Oblong", (146, 150, 142, 80, 262, 1), "الطول أكبر بوضوح من العرض، والعروض الثلاثة متقاربة"),
    ("diamond", "ماسي", "Diamond", (112, 184, 104, 26, 236, 0), "الوجنتان أعرض جزء بوضوح، والجبهة والفك ضيقان"),
]

def face(cx, top, F, C, J, chin, L, sharp):
    r = [(F*0.36, top+L*0.04), (F/2, top+L*0.2), (C/2, top+L*0.5)]
    r += [(J/2, top+L*0.78), (J/2-6, top+L*0.85)] if sharp else [(J/2, top+L*0.8)]
    r += [(chin/2, top+L*0.97)]
    right = [(cx+x, y) for x, y in r]
    left = [(cx-x, y) for x, y in reversed(r)]
    return [(cx, top)] + right + [(cx, top+L)] + left

def shapes_grid():
    b = ""
    for i, (key, ar, en, (F, C, J, chin, L, sharp), note) in enumerate(SHAPES):
        col, row = i % 3, i // 3
        cx, top = 180 + col*320, 120 + row*400 + (270-L)/2
        b += f'<path d="{smooth(face(cx, top, F, C, J, chin, L, sharp))}" fill="{SKIN}" stroke="#c98f7c" stroke-width="3"/>'
        for frac, w, col_ in ((0.2, F, "#2f7a8a"), (0.5, C, ACC), (0.8 if not sharp else 0.78, J, "#8a5a2f")):
            y = top + L*frac
            b += f'<line x1="{cx-w/2}" y1="{y}" x2="{cx+w/2}" y2="{y}" stroke="{col_}" stroke-width="2.4" stroke-dasharray="6 4"/>'
        b += f'<line x1="{cx}" y1="{top}" x2="{cx}" y2="{top+L}" stroke="#555" stroke-width="1.6" stroke-dasharray="3 4"/>'
        ty = 120 + row*400 + 300
        b += f'<text x="{cx}" y="{ty}" text-anchor="middle" font-size="26" font-weight="bold" fill="{INK}" direction="rtl">{ar}</text>'
        b += f'<text x="{cx}" y="{ty+22}" text-anchor="middle" font-size="16" fill="#7a6660">{en}</text>'
        words = note.split("، ")
        for k, line in enumerate(words):
            b += f'<text x="{cx}" y="{ty+46+k*20}" text-anchor="middle" font-size="15" fill="{INK}" direction="rtl">{line}</text>'
    legend = [("#2f7a8a", "عرض الجبهة"), (ACC, "عرض الوجنتين"), ("#8a5a2f", "عرض الفك"), ("#555", "طول الوجه")]
    for k, (c, t) in enumerate(legend):
        x = 860 - k*215
        b += f'<line x1="{x}" y1="935" x2="{x+40}" y2="935" stroke="{c}" stroke-width="3" stroke-dasharray="6 4"/>'
        b += f'<text x="{x-10}" y="941" text-anchor="start" font-size="18" fill="{INK}" direction="rtl">{t}</text>'
    return page(1000, 970, "أشكال الوجه الستة", b, "قارني العروض الثلاثة والطول لتعرفي شكل وجهك")

def measure():
    cx, top, L = 380, 110, 400
    lx = cx + 370
    pts = face(cx, top, 250, 285, 205, 70, L, 0)
    b = f'<path d="{smooth(pts)}" fill="{SKIN}" stroke="#c98f7c" stroke-width="3"/>'
    b += f'<path d="M335,255 C350,245 375,245 390,255 M410,255 C425,245 450,245 465,255" stroke="#5a3b2e" stroke-width="7" fill="none" stroke-linecap="round"/>'
    b += f'<path d="M340,290 C355,280 375,280 388,290 C375,298 355,298 340,290Z M412,290 C425,280 445,280 460,290 C445,298 425,298 412,290Z" fill="#fff" stroke="{INK}" stroke-width="2"/>'
    b += f'<path d="M370,420 C385,412 395,414 400,416 C405,414 415,412 430,420 C415,432 385,432 370,420Z" fill="#c2405d"/>'
    rows = [(0.2, 250, "#2f7a8a", "1", "عرض الجبهة", "Forehead width: أعرض نقطة في الجبهة"),
            (0.5, 285, ACC, "2", "عرض الوجنتين", "Cheekbone width: من بروز إلى بروز تحت العينين"),
            (0.8, 205, "#8a5a2f", "3", "عرض الفك", "Jaw width: من زاوية الفك إلى الأخرى")]
    for frac, w, c, n, ar, en in rows:
        y = top + L*frac
        b += f'<line x1="{cx-w/2}" y1="{y}" x2="{cx+w/2}" y2="{y}" stroke="{c}" stroke-width="3"/>'
        b += f'<circle cx="{cx-w/2-22}" cy="{y}" r="15" fill="{c}"/><text x="{cx-w/2-22}" y="{y+6}" text-anchor="middle" font-size="17" fill="#fff" font-weight="bold">{n}</text>'
        b += f'<text x="{cx+w/2+30}" y="{y}" text-anchor="end" font-size="21" font-weight="bold" fill="{INK}" direction="rtl">{ar}</text>'
        b += f'<text x="{cx+w/2+30}" y="{y+22}" text-anchor="start" font-size="14" fill="#7a6660">{en.split(":")[0]}</text>'
    b += f'<line x1="{lx}" y1="{top}" x2="{lx}" y2="{top+L}" stroke="#555" stroke-width="3"/>'
    b += f'<line x1="{lx}" y1="{top}" x2="{cx}" y2="{top}" stroke="#555" stroke-dasharray="4 4"/><line x1="{lx}" y1="{top+L}" x2="{cx}" y2="{top+L}" stroke="#555" stroke-dasharray="4 4"/>'
    b += f'<circle cx="{lx}" cy="{top+L/2}" r="15" fill="#555"/><text x="{lx}" y="{top+L/2+6}" text-anchor="middle" font-size="17" fill="#fff" font-weight="bold">4</text>'
    b += f'<text x="{lx+25}" y="{top+L/2-6}" text-anchor="end" font-size="21" font-weight="bold" fill="{INK}" direction="rtl">طول الوجه</text>'
    b += f'<text x="{lx+25}" y="{top+L/2+16}" text-anchor="start" font-size="14" fill="#7a6660">Face length: hairline → chin</text>'
    b += f'<text x="{lx+25}" y="{top+L/2+38}" text-anchor="end" font-size="15" fill="#7a6660" direction="rtl">من منبت الشعر إلى أسفل الذقن</text>'
    tips = ["قفي أمام المرآة في ضوء النهار، والشعر مرفوع عن الوجه.",
            "قيسي بشريط قياس ليّن، أو على صورة أمامية بالمسطرة.",
            "اكتبي الأرقام الأربعة، ثم قارنيها بجدول الأشكال."]
    for k, t in enumerate(tips):
        b += f'<text x="960" y="{570+k*28}" text-anchor="start" font-size="18" fill="{INK}" direction="rtl">{k+1}. {t}</text>'
    return page(1000, 680, "كيف تقيسين وجهك؟ أربعة قياسات", b)

def eye_shape(cx, cy, kind):
    w, h = 150, 52
    up, low, tilt, lid, hood = 1.0, 0.75, 0, True, False
    if kind == "round": h, low = 70, 0.95
    if kind == "upturned": tilt = -14
    if kind == "downturned": tilt = 14
    if kind == "monolid": lid, h = False, 44
    if kind == "hooded": hood = True
    x0, x1 = cx - w/2, cx + w/2
    y0, y1 = cy, cy + tilt
    top = f"M{x0},{y0} C{x0+w*0.3},{cy-h*up} {x0+w*0.7},{cy-h*up} {x1},{y1}"
    bot = f"C{x0+w*0.7},{cy+h*low*0.8} {x0+w*0.3},{cy+h*low*0.8} {x0},{y0}"
    s = f'<path d="{top} {bot}Z" fill="#fff" stroke="{INK}" stroke-width="3"/>'
    s += f'<circle cx="{cx}" cy="{cy-h*0.12+tilt/2}" r="{h*0.42}" fill="#6b4a2f"/><circle cx="{cx}" cy="{cy-h*0.12+tilt/2}" r="{h*0.17}" fill="#1b1210"/>'
    s += f'<path d="{top}" fill="none" stroke="#1b1210" stroke-width="5"/>'
    if lid:
        s += f'<path d="M{x0+10},{cy-h*0.75} C{x0+w*0.3},{cy-h*1.35} {x0+w*0.7},{cy-h*1.35} {x1-8},{y1-h*0.75}" fill="none" stroke="#b9826d" stroke-width="3"/>'
    if hood:
        s += f'<path d="M{x0-6},{cy-h*0.5} C{x0+w*0.3},{cy-h*1.25} {x0+w*0.75},{cy-h*1.15} {x1+14},{y1-h*0.05}" fill="none" stroke="#b9826d" stroke-width="7"/>'
    s += f'<path d="M{x0-30},{cy-h*1.75} C{x0+w*0.3},{cy-h*2.4} {x0+w*0.8},{cy-h*2.3} {x1+30},{cy-h*1.6+tilt}" fill="none" stroke="#5a3b2e" stroke-width="10" stroke-linecap="round"/>'
    if kind in ("upturned", "downturned"):
        s += f'<line x1="{x0-25}" y1="{y0}" x2="{x1+25}" y2="{y0}" stroke="#2f7a8a" stroke-width="1.6" stroke-dasharray="5 4"/>'
    return s

EYES = [("almond", "لوزية", "Almond", "أطول من عرضها، وزاويتاها مدببتان"),
        ("round", "مستديرة", "Round", "يظهر بياض العين فوق القزحية أو تحتها"),
        ("hooded", "ذات جفن مغطّى", "Hooded", "طية الجلد تغطي الجفن المتحرك"),
        ("monolid", "أحادية الجفن", "Monolid", "لا تظهر ثنية واضحة في الجفن"),
        ("upturned", "مرفوعة الطرف", "Upturned", "اللحاظ أعلى بوضوح من الموق"),
        ("downturned", "منحدرة الطرف", "Downturned", "اللحاظ أخفض من الموق")]

def eyes_grid():
    b = ""
    for i, (k, ar, en, note) in enumerate(EYES):
        col, row = i % 3, i // 3
        cx, cy = 175 + col*325, 300 + row*340
        b += f'<rect x="{cx-150}" y="{cy-200}" width="300" height="320" rx="24" fill="{SKIN}" opacity=".55"/>'
        b += eye_shape(cx, cy, k)
        b += f'<text x="{cx}" y="{cy+72}" text-anchor="middle" font-size="25" font-weight="bold" fill="{INK}" direction="rtl">{ar}</text>'
        b += f'<text x="{cx}" y="{cy+92}" text-anchor="middle" font-size="15" fill="#7a6660">{en}</text>'
        b += f'<text x="{cx}" y="{cy+113}" text-anchor="middle" font-size="15" fill="{INK}" direction="rtl">{note}</text>'
    b += '<text x="500" y="785" text-anchor="middle" font-size="16" fill="#2f7a8a" direction="rtl">الخط المتقطع: مستوى المُوق، لمقارنة ارتفاع اللحاظ</text>'
    return page(1000, 820, "أشكال العيون الشائعة", b, "قد تجتمع صفتان في عين واحدة، مثل لوزية ومنحدرة الطرف")

def lip(cx, cy, w=200, up=34, low=40, bow=14, peak=0.18):
    hw = w/2; pk = w*peak
    top = (f"M{cx-hw},{cy} C{cx-hw*0.6},{cy-up*0.5} {cx-pk-20},{cy-up} {cx-pk},{cy-up} "
           f"C{cx-pk/2},{cy-up} {cx-4},{cy-up+bow} {cx},{cy-up+bow} C{cx+4},{cy-up+bow} {cx+pk/2},{cy-up} {cx+pk},{cy-up} "
           f"C{cx+pk+20},{cy-up} {cx+hw*0.6},{cy-up*0.5} {cx+hw},{cy}")
    mid = f"C{cx+hw*0.5},{cy+5} {cx+15},{cy+3} {cx},{cy+7} C{cx-15},{cy+3} {cx-hw*0.5},{cy+5} {cx-hw},{cy}Z"
    lower = (f"M{cx-hw},{cy} C{cx-hw*0.5},{cy+5} {cx-15},{cy+3} {cx},{cy+7} C{cx+15},{cy+3} {cx+hw*0.5},{cy+5} {cx+hw},{cy} "
             f"C{cx+hw*0.75},{cy+low*0.9} {cx+hw*0.4},{cy+low} {cx},{cy+low} C{cx-hw*0.4},{cy+low} {cx-hw*0.75},{cy+low*0.9} {cx-hw},{cy}Z")
    return f'<path d="{top} {mid}" fill="#c2405d"/><path d="{lower}" fill="#d45a72"/>'

LIPS = [("متوازنتان", "Balanced", "الشفة السفلى أكبر قليلاً من العليا", dict()),
        ("ممتلئتان", "Full", "الشفتان سميكتان بوضوح", dict(up=46, low=56, bow=16)),
        ("رفيعتان", "Thin", "الشفتان رقيقتان", dict(up=18, low=22, bow=7)),
        ("الشفة العليا أرفع", "Thin upper lip", "العليا أرفع بوضوح من السفلى", dict(up=18, low=48, bow=7)),
        ("قوس كيوبيد واضح", "Defined Cupid's bow", "قمّتان حادّتان وانخفاض عميق", dict(bow=20, peak=0.14)),
        ("قوس كيوبيد ناعم", "Soft Cupid's bow", "الحافة العليا شبه مستقيمة", dict(bow=4, peak=0.24, up=30))]

def lips_grid():
    b = ""
    for i, (ar, en, note, kw) in enumerate(LIPS):
        col, row = i % 3, i // 3
        cx, cy = 175 + col*325, 220 + row*270
        b += f'<rect x="{cx-150}" y="{cy-110}" width="300" height="245" rx="24" fill="{SKIN}" opacity=".55"/>'
        b += lip(cx, cy, **kw)
        b += f'<text x="{cx}" y="{cy+80}" text-anchor="middle" font-size="24" font-weight="bold" fill="{INK}" direction="rtl">{ar}</text>'
        b += f'<text x="{cx}" y="{cy+100}" text-anchor="middle" font-size="15" fill="#7a6660">{en}</text>'
        b += f'<text x="{cx}" y="{cy+121}" text-anchor="middle" font-size="15" fill="{INK}" direction="rtl">{note}</text>'
    return page(1000, 670, "أشكال الشفاه", b, "قارني سُمك الشفة العليا بالسفلى، ثم وضوح قوس كيوبيد")

def undertone():
    cols = [("دافئة", "Warm", "#e7b98f", "#5f8f5a", "#d4a64a", "الذهبي", "عروق مخضرّة · يناسبك الذهبي"),
            ("محايدة", "Neutral", "#e3bba0", "#5f7f8a", "#c9b27a", "الذهبي والفضي", "عروق بين الأزرق والأخضر · يناسبك الاثنان"),
            ("باردة", "Cool", "#ecc4bc", "#5d5f9a", "#b9c0c8", "الفضي", "عروق زرقاء أو بنفسجية · يناسبك الفضي")]
    b = ""
    for i, (ar, en, skin, vein, metal, mname, note) in enumerate(cols):
        cx = 830 - i*315
        b += f'<path d="M{cx-60},140 L{cx-50},430 L{cx+50},430 L{cx+60},140Z" fill="{skin}" stroke="#c98f7c" stroke-width="2"/>'
        b += f'<path d="M{cx-15},150 C{cx-25},230 {cx-5},300 {cx-20},420 M{cx+15},150 C{cx+5},240 {cx+25},320 {cx+12},420 M{cx-5},260 C{cx},270 {cx+8},285 {cx+12},300" stroke="{vein}" stroke-width="5" fill="none" stroke-linecap="round"/>'
        b += f'<rect x="{cx-58}" y="340" width="116" height="26" rx="13" fill="{metal}" stroke="#7a6660"/>'
        b += f'<text x="{cx}" y="475" text-anchor="middle" font-size="28" font-weight="bold" fill="{INK}" direction="rtl">{ar}</text>'
        b += f'<text x="{cx}" y="498" text-anchor="middle" font-size="16" fill="#7a6660">{en}</text>'
        b += f'<text x="{cx}" y="525" text-anchor="middle" font-size="16" fill="{INK}" direction="rtl">{note}</text>'
    b += '<text x="500" y="575" text-anchor="middle" font-size="16" fill="#2f7a8a" direction="rtl">اختبارات تقريبية: افحصي في ضوء النهار، واعتمدي النتيجة التي تتكرر في أكثر الاختبارات</text>'
    return page(1000, 610, "الدرجة التحتية: اختبار العروق والمعدن", b)

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    for name, fn in [("face-shapes", shapes_grid), ("face-measure", measure), ("eye-shapes", eyes_grid),
                     ("lip-shapes", lips_grid), ("undertone", undertone)]:
        (out / f"{name}.svg").write_text(fn(), encoding="utf-8"); print("wrote", name)
