"""Draws the unit-6 diagrams of the makeup course: Cupid's bow steps, lip balancing
with liner, lipstick shades by skin depth and undertone, long-wear layers."""
import sys, pathlib
from make_face_diagrams import INK, ACC, SKIN
from make_shape_diagrams import page
from make_contour_diagrams import DEFS

def t(x, y, s, size=18, w="normal", fill=INK, anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{w}" fill="{fill}" direction="rtl">{s}</text>'

def lip_paths(cx, cy, w=200, up=34, low=40, bow=14, peak=0.18):
    hw = w/2; pk = w*peak
    top = (f"M{cx-hw},{cy} C{cx-hw*0.6},{cy-up*0.5} {cx-pk-20},{cy-up} {cx-pk},{cy-up} "
           f"C{cx-pk/2},{cy-up} {cx-4},{cy-up+bow} {cx},{cy-up+bow} C{cx+4},{cy-up+bow} {cx+pk/2},{cy-up} {cx+pk},{cy-up} "
           f"C{cx+pk+20},{cy-up} {cx+hw*0.6},{cy-up*0.5} {cx+hw},{cy}")
    mid = f"C{cx+hw*0.5},{cy+5} {cx+15},{cy+3} {cx},{cy+7} C{cx-15},{cy+3} {cx-hw*0.5},{cy+5} {cx-hw},{cy}Z"
    lower = (f"M{cx-hw},{cy} C{cx-hw*0.75},{cy+low*0.9} {cx-hw*0.4},{cy+low} {cx},{cy+low} "
             f"C{cx+hw*0.4},{cy+low} {cx+hw*0.75},{cy+low*0.9} {cx+hw},{cy}")
    return top, mid, lower

def lips(cx, cy, fill_top="#c2405d", fill_low="#d45a72", **kw):
    top, mid, lower = lip_paths(cx, cy, **kw)
    lowfill = lower + f" C{cx+kw.get('w',200)/4},{cy+5} {cx+15},{cy+3} {cx},{cy+7} C{cx-15},{cy+3} {cx-kw.get('w',200)/4},{cy+5} {cx-kw.get('w',200)/2},{cy}Z"
    return f'<path d="{top} {mid}" fill="{fill_top}"/><path d="{lowfill}" fill="{fill_low}"/>'

def outline(cx, cy, color="#7a1f35", width=3, dash="", part="both", **kw):
    top, _, lower = lip_paths(cx, cy, **kw)
    d = f' stroke-dasharray="{dash}"' if dash else ""
    s = ""
    if part in ("both", "top"): s += f'<path d="{top}" fill="none" stroke="{color}" stroke-width="{width}"{d} stroke-linecap="round"/>'
    if part in ("both", "low"): s += f'<path d="{lower}" fill="none" stroke="{color}" stroke-width="{width}"{d} stroke-linecap="round"/>'
    return s

NATURAL = ("#e7a3a3", "#eeb3b1")

def panel(cx, cy, w, h):
    return f'<rect x="{cx-w/2}" y="{cy-h/2}" width="{w}" height="{h}" rx="24" fill="{SKIN}" opacity=".7"/>'

def bow_steps():
    b = DEFS
    cells = [(745, 230), (255, 230), (745, 520), (255, 520)]
    texts = [("1. علامة X على القوس", "خطان قصيران من القمتين يتقاطعان فوق انخفاض القوس"),
             ("2. من القمتين إلى الزاويتين", "تابعي حافة الشفة العليا بخطوط قصيرة من كل قمة نحو زاوية الفم"),
             ("3. الشفة السفلى", "خط في الوسط أولاً، ثم إلى الزاويتين على الحافة الطبيعية"),
             ("4. اللون والضوء", "املئي الشفتين، ثم نقطة إضاءة صغيرة فوق القمتين")]
    for k, ((cx, cy), (h1, h2)) in enumerate(zip(cells, texts)):
        b += panel(cx, cy+10, 440, 250)
        ly = cy + 10
        if k < 3:
            b += lips(cx, ly, *NATURAL)
        else:
            b += lips(cx, ly)
        pk = 200*0.18
        if k == 0:
            b += f'<path d="M{cx-pk-6},{ly-34-14} L{cx+12},{ly-34+14+10} M{cx+pk+6},{ly-34-14} L{cx-12},{ly-34+14+10}" stroke="#7a1f35" stroke-width="3.5" stroke-linecap="round"/>'
        if k >= 1 and k < 3:
            b += outline(cx, ly, part="top")
        if k == 2:
            b += outline(cx, ly, part="low")
        if k == 3:
            b += outline(cx, ly, color="#8c2440", width=2.5)
            for sx in (-pk, pk):
                b += f'<ellipse cx="{cx+sx}" cy="{ly-34-8}" rx="13" ry="6" fill="#ffffff" filter="url(#soft)"/><ellipse cx="{cx+sx}" cy="{ly-34-8}" rx="7" ry="3.5" fill="#ffffff" stroke="#e8c9a6" stroke-width="1"/>'
        b += t(cx, cy+100, h1, 21, "bold") + t(cx, cy+125, h2, 15)
    return page(1000, 680, "إبراز قوس كيوبيد بقلم التحديد", b, "قلم بلون الشفاه الطبيعي أو بلون أحمر الشفاه، وخطوط قصيرة لا خط واحد طويل")

def balance():
    b = DEFS
    rows = [((745, 230), "الشفة العليا أرفع", "تحديد فوق الحافة بأقل من 1 إلى 2 ملم في وسط العليا فقط", dict(up=20, low=46, bow=8), dict(up=25, low=46, bow=8)),
            ((255, 230), "قوس كيوبيد ناعم", "رسم قمتين خفيفتين على الحافة دون الابتعاد عنها", dict(bow=3, peak=0.24, up=30), dict(bow=11, peak=0.19, up=32)),
            ((745, 520), "شفتان رفيعتان", "تحديد على الحافة تماماً، ولون فاتح أو لمعة في الوسط", dict(up=18, low=22, bow=7), dict(up=20, low=24, bow=7)),
            ((255, 520), "شفتان ممتلئتان", "تحديد على الحافة، ولون متوسط أو مطفي", dict(up=46, low=56, bow=16), dict(up=46, low=56, bow=16))]
    for (cx, cy), h1, h2, nat, line in rows:
        b += panel(cx, cy+10, 440, 250)
        ly = cy + 15
        b += lips(cx, ly, *NATURAL, **nat)
        b += outline(cx, ly, color="#7a1f35", width=3, **line)
        b += outline(cx, ly, color="#b9826d", width=1.5, dash="4 4", **nat)
        b += t(cx, cy+100, h1, 21, "bold") + t(cx, cy+125, h2, 15)
    b += f'<line x1="640" y1="690" x2="680" y2="690" stroke="#7a1f35" stroke-width="3"/>' + t(630, 696, "خط قلم التحديد", 16, anchor="start")
    b += f'<line x1="400" y1="690" x2="440" y2="690" stroke="#b9826d" stroke-width="1.5" stroke-dasharray="4 4"/>' + t(390, 696, "الحافة الطبيعية", 16, anchor="start")
    return page(1000, 730, "تحديد الشفاه لتحقيق التوازن", b, "القاعدة: نبقى قريبين من الحافة الطبيعية، فالمبالغة تظهر في ضوء النهار")

CHART = [
    ("فاتحة", [[("خوخي", "#f3a083"), ("مرجاني", "#ef6f5e"), ("أحمر برتقالي", "#d9472b")],
               [("وردي ترابي", "#cf8b8b"), ("ماوف", "#b9737f"), ("أحمر كلاسيكي", "#c8223a")],
               [("وردي فاتح", "#e88aa6"), ("توتي", "#a8325e"), ("أحمر مزرق", "#b0153d")]]),
    ("قمحية وحنطية", [[("نيود كراميل", "#c58d6a"), ("طوبي", "#b5523b"), ("أحمر نحاسي", "#a63a22")],
                      [("وردي بني", "#b06e68"), ("ورد مجفف", "#a35a62"), ("أحمر نبيذي", "#9b2335")],
                      [("وردي غامق", "#c2507a"), ("برقوقي", "#8b2d55"), ("أحمر كرزي", "#a3122e")]]),
    ("سمراء وداكنة", [[("نيود بني", "#8a5238"), ("برتقالي محروق", "#a8431f"), ("أحمر طوبي", "#7f2a1b")],
                      [("شوكولاتة", "#6b3a2e"), ("نبيذي", "#6e1f2c"), ("أحمر عميق", "#8a1428")],
                      [("برقوقي غامق", "#5f1f3d"), ("توتي عميق", "#7a1a45"), ("نبيذي مزرق", "#5b1230")]]),
]
SKINS = ["#f4d7c4", "#d9a47c", "#8d5a3c"]

def chart():
    cols = ["دافئة", "محايدة", "باردة"]
    b = ""
    for j, c in enumerate(cols):
        b += t(760 - j*250, 140, c, 24, "bold", ACC)
    for i, (skin, rows) in enumerate(CHART):
        y = 180 + i*175
        b += f'<rect x="895" y="{y}" width="90" height="150" rx="18" fill="{SKINS[i]}"/>' + t(940, y+85, skin.split(" ")[0], 17, "bold", "#fff" if i == 2 else INK)
        if " " in skin: b += t(940, y+108, " ".join(skin.split(" ")[1:]), 15, fill="#fff" if i == 2 else INK)
        for j, sw in enumerate(rows[0:3]):
            pass
        for j in range(3):
            cx = 760 - j*250
            b += f'<rect x="{cx-115}" y="{y}" width="230" height="150" rx="18" fill="{SKINS[i]}" opacity=".45"/>'
            for k, (name, col) in enumerate(rows[j]):
                x = cx + 70 - k*70
                b += f'<circle cx="{x}" cy="{y+55}" r="27" fill="{col}"/>' + t(x, y+108 + (20 if k == 1 else 0), name, 14)
    b += t(500, 715, "جربي اللون على الشفاه أو على طرف الإصبع، لأن لون الشفاه الطبيعي يغيّر النتيجة", 17, fill="#2f7a8a")
    return page(1000, 750, "ألوان أحمر الشفاه حسب البشرة والدرجة التحتية", b, "أمثلة للبداية، لا قواعد صارمة: النيود ثم اللون الوسط ثم الأحمر المناسب")

def layers():
    steps = [("1", "بلسم مرطب", "ثم امسحي الزائد", NATURAL, None),
             ("2", "قلم التحديد", "حددي واملئي الشفة كلها", NATURAL, "liner"),
             ("3", "أحمر الشفاه", "بالفرشاة من الوسط إلى الخارج", ("#c2405d", "#d45a72"), "liner"),
             ("4", "منديل", "اضغطي الشفتين على منديل", ("#b64a62", "#c76076"), None),
             ("5", "بودرة شفافة", "عبر المنديل بخفة", ("#b8566b", "#c86a7c"), None),
             ("6", "طبقة ثانية", "ونظفي الحواف بالكونسيلر", ("#b0304f", "#c44a66"), "liner")]
    b = ""
    for k, (n, h, s, fills, extra) in enumerate(steps):
        col, row = k % 3, k // 3
        cx, cy = 830 - col*330, 220 + row*260
        b += panel(cx, cy+20, 300, 230)
        b += lips(cx, cy, *fills, w=160, up=27, low=32, bow=11)
        if extra: b += outline(cx, cy, color="#7a1f35", width=2.5, w=160, up=27, low=32, bow=11)
        if n == "4": b += f'<rect x="{cx-70}" y="{cy-60}" width="140" height="110" fill="#fff" opacity=".55" transform="rotate(-8 {cx} {cy})"/>'
        b += f'<circle cx="{cx+120}" cy="{cy-75}" r="20" fill="{ACC}"/>' + t(cx+120, cy-68, n, 20, "bold", "#fff")
        b += t(cx, cy+80, h, 21, "bold") + t(cx, cy+104, s, 15)
    b += t(500, 715, "على البشرة الجافة: قشّري الشفاه بلطف ورطبيها، والألوان المطفية تبرز الجفاف", 17, fill="#2f7a8a")
    return page(1000, 750, "ثبات أحمر الشفاه: طريقة الطبقات", b)

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    for name, fn in [("bow-steps", bow_steps), ("lip-balance", balance), ("lipstick-chart", chart), ("lip-layers", layers)]:
        (out / f"{name}.svg").write_text(fn(), encoding="utf-8"); print("wrote", name)
