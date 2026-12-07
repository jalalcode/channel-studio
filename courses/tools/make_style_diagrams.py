"""Draws the unit-8 diagrams of the makeup course: body shapes and measuring, seasonal
palettes, necklines by face shape, cuts by body shape, hijab by face shape,
earrings and accessories, and the final look card."""
import sys, pathlib
from make_face_diagrams import INK, ACC, SKIN
from make_shape_diagrams import page, smooth, face, SHAPES

def t(x, y, s, size=18, w="normal", fill=INK, anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{w}" fill="{fill}" direction="rtl">{s}</text>'

GOOD, BAD = "#2f7a3b", "#b3261e"
BODIES = [  # key, ar, en, shoulders, bust, waist, hips, rule
    ("hourglass", "الساعة الرملية", "Hourglass", 150, 148, 100, 150, "الصدر والوركان متقاربان، والخصر أضيق بوضوح"),
    ("pear", "الكمثرى (المثلث)", "Pear", 118, 120, 100, 168, "الوركان أعرض بوضوح، من الكتفين والصدر"),
    ("inverted", "المثلث المقلوب", "Inverted triangle", 178, 160, 116, 118, "الكتفان أو الصدر، أعرض من الوركين"),
    ("rectangle", "المستطيل", "Rectangle", 140, 138, 126, 140, "القياسات متقاربة، والخصر غير واضح"),
    ("apple", "التفاحة (البيضاوي)", "Apple", 144, 156, 158, 136, "الخصر يساوي الصدر أو أعرض، والوركان أضيق"),
]

def body(cx, top, S, B, W, H, fill="#e8c3b0"):
    r = [(18, top), (22, top+18), (S/2, top+40), (B/2-6, top+70), (B/2, top+100), (W/2, top+170),
         (H/2, top+240), (H/2-8, top+290), (H/2-22, top+330)]
    pts = [(cx+x, y) for x, y in r] + [(cx-x, y) for x, y in reversed(r)]
    return f'<path d="{smooth(pts)}" fill="{fill}" stroke="#a8705c" stroke-width="2.5"/>'

def body_lines(cx, top, S, B, W, H):
    s = ""
    for y, w, c in ((top+40, S, "#2f7a8a"), (top+100, B, ACC), (top+170, W, "#c9a227"), (top+240, H, "#8a5a2f")):
        s += f'<line x1="{cx-w/2-8}" y1="{y}" x2="{cx+w/2+8}" y2="{y}" stroke="{c}" stroke-width="3" stroke-dasharray="7 4"/>'
    return s

def body_shapes():
    b = ""
    for i, (k, ar, en, S, B, W, H, rule) in enumerate(BODIES):
        cx = 1090 - i*220
        b += body(cx, 130, S, B, W, H) + body_lines(cx, 130, S, B, W, H)
        b += t(cx, 505, ar, 21, "bold") + t(cx, 528, en, 15, fill="#7a6660")
        words = rule.split("، ")
        for j, w_ in enumerate(words): b += t(cx, 556+j*22, w_, 15)
    legend = [("#2f7a8a", "الكتفان"), (ACC, "الصدر"), ("#c9a227", "الخصر"), ("#8a5a2f", "الوركان")]
    for k, (c, s) in enumerate(legend):
        x = 900 - k*220
        b += f'<line x1="{x}" y1="640" x2="{x+40}" y2="640" stroke="{c}" stroke-width="3" stroke-dasharray="7 4"/>' + t(x-10, 646, s, 18, anchor="start")
    b += t(610, 690, "قيسي بشريط قياس ليّن فوق ملابس خفيفة، وقارني الأرقام لا المقاسات", 18, fill="#7a6660")
    return page(1220, 730, "أشكال الجسم الخمسة", b, "أربعة قياسات: الكتفان، والصدر، والخصر، والوركان")

SEASONS = [
    ("الربيع", "دافئة وفاتحة", 1, 0, [("#f4a582", "خوخي"), ("#ff7f66", "مرجاني"), ("#f2c94c", "أصفر دافئ"), ("#8cc152", "أخضر تفاحي"), ("#f3e3c3", "بيج كريمي"), ("#3fbfb0", "فيروزي")]),
    ("الصيف", "باردة وفاتحة", 0, 0, [("#f2b5c4", "وردي ناعم"), ("#b9a7d6", "لافندر"), ("#9cc3e6", "أزرق سماوي"), ("#9aa7b5", "رمادي مزرق"), ("#a8dcc8", "نعناعي"), ("#c76b98", "توتي خفيف")]),
    ("الخريف", "دافئة وعميقة", 1, 1, [("#6b7b3a", "زيتوني"), ("#c9a227", "خردلي"), ("#a0462f", "طوبي"), ("#5a3b2e", "بني"), ("#2f5d46", "أخضر غامق"), ("#c8642d", "برتقالي محروق")]),
    ("الشتاء", "باردة وعميقة", 0, 1, [("#111111", "أسود"), ("#ffffff", "أبيض ناصع"), ("#b0193b", "أحمر مزرق"), ("#1f2f5c", "كحلي"), ("#00805a", "زمردي"), ("#d1338f", "فوشيا")]),
]

def seasons():
    b = t(800, 118, "دافئة (ذهبي)", 20, "bold", "#a0662d") + t(330, 118, "باردة (فضي)", 20, "bold", "#4f6f8f")
    b += t(1138, 300, "فاتحة", 20, "bold", anchor="start") + t(1138, 580, "عميقة", 20, "bold", anchor="start")
    for name, sub, warm, deep, sw in SEASONS:
        x0 = 590 if warm else 120; y0 = 140 + deep*280
        b += f'<rect x="{x0}" y="{y0}" width="440" height="260" rx="20" fill="{"#fbeee4" if warm else "#eef1f6"}"/>'
        b += t(x0+220, y0+40, name, 26, "bold", ACC) + t(x0+220, y0+66, sub, 16, fill="#7a6660")
        for k, (c, n) in enumerate(sw):
            col, row = k % 3, k // 3
            cx = x0 + 365 - col*145; cy = y0 + 115 + row*80
            b += f'<rect x="{cx-45}" y="{cy-28}" width="90" height="44" rx="10" fill="{c}" stroke="#d5c8c2"/>' + t(cx, cy+36, n, 14)
    b += t(575, 715, "ابدئي بالدرجة التحتية (الدرس 2.2)، ثم بالعمق والتباين بين الشعر والعينين والبشرة", 18, fill="#7a6660")
    return page(1150, 750, "ألوانك: الفصول الأربعة", b, "أمثلة للبداية لا قواعد صارمة، والحَكَم مرآة في ضوء النهار")

NECKS = [("v", "فتحة V مرتفعة", "Modest V-neck", "الدائري والمربع", "توحي بالطول"),
         ("scoop", "دائرية واسعة", "Scoop", "المربع والقلب والبيضاوي", "تليّن الزوايا"),
         ("square", "مربعة", "Square", "البيضاوي والقلب", "تعاكس الاستدارة"),
         ("crew", "دائرية عالية", "Crew", "المستطيل والبيضاوي", "تقصّر الطول"),
         ("boat", "القارب", "Boat", "المستطيل والقلب", "تعرّض الأعلى"),
         ("collar", "ياقة عالية", "High collar", "المستطيل والبيضاوي", "تجنبيها مع الوجه الدائري")]

def bodice(cx, top, kind):
    g = "#7d68a8"
    s = f'<path d="M{cx-22},{top-40} L{cx-22},{top} L{cx+22},{top} L{cx+22},{top-40}Z" fill="#e8c3b0"/>'
    s += f'<path d="M{cx-30},{top} Q{cx-80},{top+5} {cx-110},{top+30} L{cx-100},{top+170} L{cx+100},{top+170} L{cx+110},{top+30} Q{cx+80},{top+5} {cx+30},{top}Z" fill="{g}"/>'
    skin = "#e8c3b0"
    cut = {"v": f"M{cx-30},{top} L{cx},{top+55} L{cx+30},{top}Z",
           "scoop": f"M{cx-48},{top+3} Q{cx},{top+80} {cx+48},{top+3}Z",
           "square": f"M{cx-40},{top+2} L{cx-40},{top+48} L{cx+40},{top+48} L{cx+40},{top+2}Z",
           "crew": f"M{cx-30},{top} Q{cx},{top+22} {cx+30},{top}Z",
           "boat": f"M{cx-78},{top+6} Q{cx},{top+30} {cx+78},{top+6} Q{cx},{top-2} {cx-78},{top+6}Z",
           "collar": ""}[kind]
    if cut: s += f'<path d="{cut}" fill="{skin}"/>'
    if kind == "collar":
        s += f'<path d="M{cx-26},{top-28} L{cx-30},{top+4} Q{cx},{top+12} {cx+30},{top+4} L{cx+26},{top-28} Q{cx},{top-22} {cx-26},{top-28}Z" fill="#5f4d88"/>'
    return s

def necklines():
    b = ""
    for i, (k, ar, en, faces, why) in enumerate(NECKS):
        col, row = i % 3, i // 3
        cx = 860 - col*310; top = 170 + row*330
        b += f'<rect x="{cx-140}" y="{top-80}" width="280" height="310" rx="18" fill="{SKIN}" opacity=".6"/>'
        b += bodice(cx, top, k)
        b += t(cx, top+135, ar, 21, "bold", "#fff")
        b += t(cx, top+200, "تناسب: " + faces, 16, "bold", GOOD if k != "collar" else INK)
        b += t(cx, top+222, why, 15, fill="#7a6660" if k != "collar" else BAD)
    b += t(560, 780, "القاعدة: الفتحة التي تكرّر شكل الوجه تبرزه، والتي تعاكسه توازنه", 20, "bold", ACC)
    return page(1120, 820, "فتحات العنق حسب شكل الوجه", b, "مع الحجاب تظهر الياقة أسفله، والقاعدة نفسها تنطبق على لفّته")

CUTS = {"hourglass": ("أبرزي الخصر: فستان لفّ، حزام رفيع على العباءة", "قصّات واسعة بلا خصر"),
        "pear": ("تفاصيل وألوان فاتحة في الأعلى، وتنورة بقصّة A", "تفاصيل كثيرة على الوركين"),
        "inverted": ("فتحة V، وتنورة أو بنطال واسع", "أكتاف منفوخة أو وسادات أكتاف"),
        "rectangle": ("حزام أو قصّة تحدد الخصر، وطبقات", "قصّات مستقيمة ضيقة كلها"),
        "apple": ("خطوط طولية، وقصّة إمباير، وعباءة مفتوحة", "حزام عريض على وسط البطن")}

def cuts():
    b = ""
    for i, (k, ar, en, S, B, W, H, rule) in enumerate(BODIES):
        y = 110 + i*150
        b += f'<rect x="60" y="{y}" width="1000" height="136" rx="18" fill="{SKIN}" opacity=".6"/>'
        b += f'<g transform="translate({990},{y+8}) scale(.34) translate(-0,-0)">{body(0, 0, S, B, W, H)}</g>'
        good, bad = CUTS[k]
        b += t(915, y+44, ar, 22, "bold", anchor="start")
        b += t(915, y+82, "✓ " + good, 19, fill=GOOD, anchor="start")
        b += t(915, y+114, "✗ " + bad, 18, fill=BAD, anchor="start")
    b += t(560, 880, "الهدف: إبراز التناسق، لا إخفاء الجسم. والقصّات الطويلة الساترة تتبع القاعدة نفسها", 18, fill="#7a6660")
    return page(1120, 920, "القصّات حسب شكل الجسم", b, "✓ ما يبرز التناسق · ✗ ما يخلّ به")

HIJAB = {  # vol top, temple, jaw, front edge (fraction of length), opening narrowing, note
    "oval": (26, 30, 30, .14, 0, "أغلب اللفّات تناسبه"),
    "round": (48, 16, 16, .12, 14, "ارتفاع خفيف فوق الرأس، وجانبان منسدلان دون عرض"),
    "square": (30, 30, 42, .14, 8, "إطار بيضاوي ناعم، ولفّة غير مشدودة تحت الذقن"),
    "heart": (10, 18, 42, .19, 10, "حجم قليل فوق الرأس، وامتلاء عند الفك"),
    "oblong": (4, 42, 36, .22, 0, "الحافة أنزل على الجبهة، وحجم عند الجانبين"),
    "diamond": (24, 38, 34, .16, 14, "امتلاء عند الصدغين، وتغطية خفيفة لعرض الوجنتين"),
}
HCOL = {"oval": "#8d6e8f", "round": "#4f6f8f", "square": "#a0662d", "heart": "#6f9a6b", "oblong": "#b0306a", "diamond": "#5a6b7a"}

def hijab_face(i, key, ar, F, C, J, chin, L, sharp, cx, top):
    vol, tem, jaw, edge, nar, note = HIJAB[key]
    col = HCOL[key]
    r = [(F/2+tem*.8, top+L*.12), (C/2+tem, top+L*.45), (J/2+jaw, top+L*.85), (J/2+jaw+40, top+L+60), (150, top+L+120)]
    pts = [(cx, top-vol)] + [(cx+x, y) for x, y in r] + [(cx, top+L+135)] + [(cx-x, y) for x, y in reversed(r)]
    s = f'<path d="{smooth(pts)}" fill="{col}"/>'
    ey = top + L*edge; o = C/2 - nar
    clip = (f'M{cx-o-10},{ey+30} Q{cx},{ey-30} {cx+o+10},{ey+30} L{cx+o},{top+L*.62} '
            f'Q{cx+o*.85},{top+L+12} {cx},{top+L+14} Q{cx-o*.85},{top+L+12} {cx-o},{top+L*.62}Z')
    s += f'<clipPath id="hc{i}"><path d="{clip}"/></clipPath>'
    s += f'<path d="{smooth(face(cx, top, F, C, J, chin, L, sharp))}" fill="{SKIN}" clip-path="url(#hc{i})"/>'
    s += f'<path d="{clip}" fill="none" stroke="{col}" stroke-width="5" opacity=".9"/>'
    y = lambda f: top + L*f
    s += (f'<path d="M{cx-42},{y(.42)} q14,-8 28,0 q-14,6 -28,0Z M{cx+42},{y(.42)} q-14,-8 -28,0 q14,6 28,0Z" fill="#fff" stroke="{INK}" stroke-width="1.3"/>'
          f'<path d="M{cx-46},{y(.34)} q18,-8 34,-2 M{cx+46},{y(.34)} q-18,-8 -34,-2" stroke="#5a3b2e" stroke-width="4" fill="none" stroke-linecap="round"/>'
          f'<path d="M{cx-18},{y(.74)} q9,-5 18,-2 q9,-3 18,2 q-18,9 -36,0Z" fill="#c2405d"/>')
    return s

def hijab():
    b = ""
    for i, (key, ar, en, (F, C, J, chin, L, sharp), _) in enumerate(SHAPES):
        col, row = i % 3, i // 3
        cx = 860 - col*330; top = 160 + row*560 + (262-L)/2
        b += hijab_face(i, key, ar, F, C, J, chin, L, sharp, cx, top)
        ty = 160 + row*560 + 445
        b += t(cx, ty, f"الوجه {ar}", 22, "bold")
        note = HIJAB[key][5].split("، ")
        for k, n in enumerate(note): b += t(cx, ty+26+k*22, n, 16)
    b += t(530, 1270, "اللون: من لوحة فصلك قرب الوجه، والقماش: الشيفون ينسدل طولياً، والقطن يعطي حجماً", 18, fill="#7a6660")
    return page(1060, 1310, "لفّة الحجاب حسب شكل الوجه", b, "الهدف: إطار يوازن الوجه، كما فعلنا بالكونتور")

EAR = [("oval", "بيضاوي", "أغلب الأشكال", "any"), ("round", "دائري", "أقراط طويلة متدلية", "drop"),
       ("square", "مربع", "حلقات وأشكال دائرية", "hoop"), ("heart", "قلب", "قطرة أعرض من الأسفل", "tear"),
       ("oblong", "مستطيل (طويل)", "أقراط قصيرة عريضة", "stud")]

def earring(x, y, kind, c="#c9a227"):
    if kind == "drop": return f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y+46}" stroke="{c}" stroke-width="3"/><circle cx="{x}" cy="{y+52}" r="7" fill="{c}"/>'
    if kind == "hoop": return f'<circle cx="{x}" cy="{y+20}" r="17" fill="none" stroke="{c}" stroke-width="4"/>'
    if kind == "tear": return f'<path d="M{x},{y} C{x-18},{y+30} {x-16},{y+46} {x},{y+46} C{x+16},{y+46} {x+18},{y+30} {x},{y}Z" fill="{c}"/>'
    if kind == "stud": return f'<circle cx="{x}" cy="{y+8}" r="11" fill="{c}"/>'
    return f'<circle cx="{x}" cy="{y+6}" r="6" fill="{c}"/><line x1="{x}" y1="{y+12}" x2="{x}" y2="{y+26}" stroke="{c}" stroke-width="3"/><circle cx="{x}" cy="{y+30}" r="6" fill="{c}"/>'

def accessories():
    b = ""
    shapes = {k: p for k, _, _, p, _ in SHAPES}
    for i, (key, ar, rule, kind) in enumerate(EAR):
        F, C, J, chin, L, sharp = shapes[key]
        cx = 1000 - i*215; sc = .7; L2 = L*sc
        top = 150 + (262*sc - L2)/2
        b += f'<g transform="translate({cx},{top}) scale({sc}) translate({-cx},{-top})"><path d="{smooth(face(cx, top, F, C, J, chin, L, sharp))}" fill="{SKIN}" stroke="#c98f7c" stroke-width="3"/></g>'
        ey = top + L2*.52
        for s in (-1, 1): b += earring(cx + s*(C*sc/2+6), ey, kind)
        b += t(cx, 400, ar, 21, "bold") + t(cx, 428, rule, 16, fill=GOOD)
    rules = [("قطعة بارزة واحدة", "قرط كبير أو قلادة كبيرة أو بروش لافت، لا كلها معاً"),
             ("مع الحجاب", "بروش صغير عند الكتف، وقلادة فوق الحجاب بطول يوازن الوجه"),
             ("المعدن والدرجة", "الذهبي للدرجة الدافئة غالباً، والفضي للباردة"),
             ("الحقيبة والحذاء", "لون محايد يتكرر، أو لون من لوحة فصلك")]
    for k, (h, d) in enumerate(rules):
        col, row = k % 2, k // 2
        x = 820 - col*520; y = 480 + row*110
        b += f'<rect x="{x-240}" y="{y}" width="480" height="92" rx="14" fill="{SKIN}" opacity=".7"/>'
        b += t(x+215, y+36, h, 20, "bold", ACC, "start") + t(x+215, y+70, d, 16, anchor="start")
    return page(1120, 740, "الإكسسوارات والتنسيق", b, "الأقراط حسب شكل الوجه، وقواعد التنسيق")

def look_card():
    fields = [("شكل الوجه", "الدرس 2.1"), ("الدرجة التحتية والفصل", "الدرسان 2.2 و8.2"), ("شكل الجسم", "الدرس 8.1"),
              ("المكياج: نقطة التركيز", "الوحدة 7"), ("ألوان اللباس الثلاثة", "الدرس 8.2"), ("فتحة العنق والقصّة", "الدرسان 8.3 و8.4"),
              ("الحجاب: اللفّة واللون", "الدرس 8.5"), ("الإكسسوار البارز", "الدرس 8.6")]
    b = f'<rect x="60" y="100" width="1000" height="600" rx="24" fill="#fff" stroke="{ACC}" stroke-width="3"/>'
    b += f'<rect x="90" y="130" width="260" height="540" rx="18" fill="{SKIN}" opacity=".6"/>' + t(220, 390, "صورتك", 24, "bold", "#9b8b85") + t(220, 420, "في ضوء النهار", 16, fill="#9b8b85")
    for k, (f, ref) in enumerate(fields):
        y = 150 + k*66
        b += t(1030, y+20, f, 20, "bold", anchor="start") + t(1030, y+44, ref, 13, fill="#9b8b85", anchor="start")
        b += f'<line x1="380" y1="{y+40}" x2="770" y2="{y+40}" stroke="#d5c8c2" stroke-width="2" stroke-dasharray="4 5"/>'
    b += t(560, 740, "املئي البطاقة، ثم نفّذي الإطلالة وصوّريها، وقيّميها بقائمة الفحص (الدرس 7.5)", 18, fill="#7a6660")
    return page(1120, 780, "بطاقة إطلالتي المتكاملة", b, "المشروع الختامي: من الملامح إلى المكياج واللباس")

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "."); out.mkdir(parents=True, exist_ok=True)
    for name, fn in [("body-shapes", body_shapes), ("color-seasons", seasons), ("necklines", necklines), ("body-cuts", cuts),
                     ("hijab-shapes", hijab), ("accessories", accessories), ("look-card", look_card)]:
        (out / f"{name}.svg").write_text(fn(), encoding="utf-8")
    print("ok")
