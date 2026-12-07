"""Draws the unit-7 diagrams of the makeup course: the 10-minute day routine, intensity
by look, the single focus point, the bridal plan and ten common mistakes."""
import sys, pathlib
from make_face_diagrams import INK, ACC, SKIN
from make_shape_diagrams import page
from make_contour_diagrams import DEFS, TAN

def t(x, y, s, size=18, w="normal", fill=INK, anchor="middle"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{w}" fill="{fill}" direction="rtl">{s}</text>'

PAL = ["#b0306a", "#d4677f", "#e89a7a", "#c9a227", "#6f9a6b", "#4f86a8", "#7d68a8", "#a0785a"]

def day_routine():
    steps = [("مرطب وواقي شمس", 1.5), ("بشرة خفيفة: كريم ملوّن", 2), ("كونسيلر في المواضع", 1),
             ("الحاجبان", 1.5), ("الماسكارا", 1), ("بلاشر كريمي", 1), ("الشفاه: بلسم ملوّن أو نيود", 1),
             ("بودرة خفيفة على المنطقة T", 1)]
    x0, x1, y = 1040, 60, 150
    scale = (x0 - x1) / 10
    b = ""
    x = x0
    for i, (name, m) in enumerate(steps):
        w = m * scale
        b += f'<rect x="{x-w}" y="{y}" width="{w-4}" height="60" rx="10" fill="{PAL[i]}"/>'
        b += t(x - w/2, y + 38, str(i+1), 24, "bold", "#fff")
        x -= w
    for k in range(11):
        xx = x0 - k*scale
        b += f'<line x1="{xx}" y1="{y+66}" x2="{xx}" y2="{y+76}" stroke="{INK}" stroke-width="2"/>' + t(xx, y+98, str(k), 16)
    b += t(550, y+128, "الدقائق (من اليمين إلى اليسار)", 16, fill="#7a6660")
    for i, (name, m) in enumerate(steps):
        col, row = i // 4, i % 4
        cx = 1040 - col*500; cy = 340 + row*62
        b += f'<circle cx="{cx-18}" cy="{cy-7}" r="16" fill="{PAL[i]}"/>' + t(cx-18, cy-1, str(i+1), 17, "bold", "#fff")
        mm = "دقيقة ونصف" if m == 1.5 else ("دقيقتان" if m == 2 else "دقيقة")
        b += t(cx-46, cy, f"{name}: {mm}", 20, anchor="start")
    b += t(550, 620, "القاعدة: منتجات متعددة الاستعمال، وطبقات رقيقة، ولا شيء يحتاج إلى دمج طويل", 19, "bold", ACC)
    return page(1100, 660, "إطلالة يومية في 10 دقائق", b, "ثمانية خطوات بالترتيب، والوقت التقريبي لكل خطوة")

def look_levels():
    looks = ["يومية", "عمل ودراسة", "سهرة", "عروس"]
    zones = [("البشرة", [1, 2, 2, 3]), ("الكونتور والإضاءة", [0, 1, 2, 3]), ("ظلال العيون", [1, 1, 3, 3]),
             ("الآيلاينر والكحل", [0, 1, 3, 2]), ("الرموش", [1, 1, 3, 3]), ("الخدود", [1, 1, 2, 2]), ("الشفاه", [1, 2, 3, 2])]
    b = ""
    colx = [700, 540, 380, 220]
    for x, l in zip(colx, looks):
        b += f'<rect x="{x-70}" y="110" width="140" height="48" rx="12" fill="{ACC}"/>' + t(x, 142, l, 21, "bold", "#fff")
    for r, (z, lv) in enumerate(zones):
        y = 200 + r*62
        if r % 2 == 0: b += f'<rect x="130" y="{y-30}" width="880" height="58" rx="10" fill="{SKIN}" opacity=".6"/>'
        b += t(990, y+7, z, 20, "bold", anchor="start")
        for x, v in zip(colx, lv):
            for k in range(3):
                fill = ACC if k < v else "none"
                b += f'<circle cx="{x+28-k*28}" cy="{y}" r="10" fill="{fill}" stroke="{ACC}" stroke-width="2"/>'
            if v == 0: b += t(x, y+30, "لا شيء", 13, fill="#9b8b85")
    yl = 200 + 7*62
    b += (f'<circle cx="760" cy="{yl}" r="10" fill="{ACC}"/>' + t(740, yl+6, "شدّة خفيفة", 17, anchor="start") +
          ''.join(f'<circle cx="{560-k*24}" cy="{yl}" r="10" fill="{ACC}"/>' for k in range(3)) + t(490, yl+6, "شدّة قوية", 17, anchor="start"))
    b += t(550, yl+52, "في السهرة: عينان قويتان أو شفاه قوية، والجدول يبيّن الحد الأعلى لا الإلزام", 18, fill="#7a6660")
    return page(1100, yl+90, "شدّة المكياج حسب الإطلالة", b, "كل دائرة ممتلئة درجة أقوى")

def mini_face(cx, top, eyes, lips, label, ok=True):
    L = 300; C = 115
    y = lambda f: top + L*f
    b = f'<ellipse cx="{cx}" cy="{y(.5)}" rx="{C}" ry="{L/2}" fill="{TAN}"/>'
    b += f'<path d="M{cx-C},{y(.42)} Q{cx-C},{top-20} {cx},{top-12} Q{cx+C},{top-20} {cx+C},{y(.42)} Q{cx+C-10},{y(.12)} {cx},{y(.1)} Q{cx-C+10},{y(.12)} {cx-C},{y(.42)}Z" fill="#3b2a24"/>'
    for s in (-1, 1):
        ex = cx + s*45
        if eyes == "strong":
            b += f'<ellipse cx="{ex}" cy="{y(.39)}" rx="34" ry="17" fill="#4a2c2a" opacity=".75" filter="url(#soft)"/>'
        elif eyes == "soft":
            b += f'<ellipse cx="{ex}" cy="{y(.39)}" rx="30" ry="13" fill="#b07a62" opacity=".45" filter="url(#soft)"/>'
        b += f'<path d="M{ex-24},{y(.29)} q24,-12 48,0" stroke="#3b2a24" stroke-width="5" fill="none" stroke-linecap="round" transform="scale({1 if s>0 else 1},1)"/>'
        b += f'<path d="M{ex-20},{y(.42)} q20,-12 40,0 q-20,9 -40,0Z" fill="#fff" stroke="{INK}" stroke-width="1.5"/>'
        b += f'<circle cx="{ex}" cy="{y(.42)-1}" r="6" fill="#3b2a24"/>'
        if eyes == "strong":
            ox = ex + 22*s
            b += f'<path d="M{ex-22*s},{y(.42)-1} Q{ex},{y(.42)-15} {ox},{y(.42)-2} L{ox+10*s},{y(.42)-9}" stroke="#111" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
        b += f'<ellipse cx="{cx+s*72}" cy="{y(.6)}" rx="22" ry="13" fill="#d4677f" opacity=".35" filter="url(#soft)"/>'
    b += f'<path d="M{cx-4},{y(.45)} L{cx-9},{y(.6)} q9,5 18,0 L{cx+4},{y(.45)}" fill="none" stroke="#a8705c" stroke-width="2"/>'
    lc = {"strong": "#a3122e", "soft": "#c98a80"}[lips]
    b += f'<path d="M{cx-26},{y(.73)} q13,-9 26,-3 q13,-6 26,3 q-26,14 -52,0Z" fill="{lc}"/>'
    b += t(cx, top + L + 46, label, 20, "bold", "#2f7a3b" if ok else "#b3261e")
    b += t(cx, top + L + 78, "✓ متوازنة" if ok else "✗ إفراط", 20, "bold", "#2f7a3b" if ok else "#b3261e")
    return b

def focus():
    b = DEFS
    b += mini_face(880, 140, "strong", "soft", "عينان قويتان + شفاه هادئة")
    b += mini_face(550, 140, "soft", "strong", "شفاه قوية + عينان هادئتان")
    b += mini_face(220, 140, "strong", "strong", "عينان قويتان + شفاه قوية", ok=False)
    b += t(550, 600, "اختاري نقطة تركيز واحدة، واجعلي الباقي يخدمها", 21, "bold", ACC)
    return page(1100, 640, "قاعدة نقطة التركيز الواحدة", b, "في السهرة والمناسبات")

def bride_plan():
    nodes = [("قبل 3 أشهر", ["روتين عناية ثابت", "اختيار الخبيرة أو التدرّب", "علاج طبي للبشرة إن لزم"]),
             ("قبل شهر", ["تجربة المكياج كاملة", "تصوير بالفلاش وفي النهار", "تجربة المنتجات على البشرة"]),
             ("قبل أسبوع", ["لا علاجات ولا منتجات جديدة", "ترطيب الشفاه يومياً", "نوم كافٍ وماء"]),
             ("يوم العرس", ["ترطيب وبرايمر", "منتجات ثابتة ومقاومة للماء", "تثبيت بالطبقات والبخاخ"]),
             ("حقيبة اليوم", ["أحمر الشفاه وقلمه", "مناديل وبودرة شفافة", "كونسيلر وأعواد قطن"])]
    b = f'<line x1="990" y1="170" x2="110" y2="170" stroke="{ACC}" stroke-width="5"/>'
    for i, (h, items) in enumerate(nodes):
        x = 990 - i*220
        b += f'<circle cx="{x}" cy="170" r="24" fill="{ACC}"/>' + t(x, 178, str(i+1), 22, "bold", "#fff")
        b += f'<rect x="{x-102}" y="215" width="204" height="210" rx="16" fill="{SKIN}" opacity=".75"/>'
        b += t(x, 252, h, 21, "bold", ACC)
        for k, it in enumerate(items):
            b += t(x, 296 + k*44, it, 16)
    b += t(550, 470, "تنبيه: لا تجرّبي منتجاً أو علاجاً جديداً قرب العرس، فقد يسبب تهيجاً لا وقت لعلاجه", 18, "bold", "#b3261e")
    return page(1100, 510, "خطة إطلالة العروس", b, "من ثلاثة أشهر قبل العرس إلى يومه")

MISTAKES = [("لون فاونديشن خاطئ وخط عند الفك", "جرّبي على خط الفك في ضوء النهار"),
            ("مكياج على بشرة غير محضّرة", "رطّبي قبل المكياج بدقائق"),
            ("بودرة كثيفة تحت العين", "طبقة رقيقة بفرشاة صغيرة"),
            ("كونتور قاسٍ غير مدموج", "ادمجي حتى يختفي الخط"),
            ("حاجبان داكنان بخط صلب", "لون أفتح بدرجة وخطوط كالشعر"),
            ("ظلال عيون بحدود واضحة", "ادمجي باللون الانتقالي"),
            ("ماسكارا متكتلة", "امسحي العصا، وطبقتان رقيقتان"),
            ("قلم شفاه داكن كالإطار", "قلم قريب اللون مدموج للداخل"),
            ("عينان وشفاه قويتان معاً", "نقطة تركيز واحدة"),
            ("النوم بالمكياج وفرش متسخة", "إزالة كل ليلة وتنظيف الأدوات")]

def mistakes():
    b = ""
    for i, (bad, good) in enumerate(MISTAKES):
        col, row = i % 2, i // 2
        x = 830 - col*520; y = 120 + row*112
        b += f'<rect x="{x-250}" y="{y}" width="500" height="96" rx="14" fill="{SKIN}" opacity=".7"/>'
        b += f'<circle cx="{x+215}" cy="{y+48}" r="20" fill="{ACC}"/>' + t(x+215, y+55, str(i+1), 19, "bold", "#fff")
        b += t(x+180, y+40, "✗ " + bad, 19, "bold", "#b3261e", "start")
        b += t(x+180, y+76, "✓ " + good, 18, "normal", "#2f7a3b", "start")
    return page(1100, 700, "عشرة أخطاء شائعة وتصحيحها", b, "✗ الخطأ · ✓ التصحيح")

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "."); out.mkdir(parents=True, exist_ok=True)
    for name, fn in [("day-routine", day_routine), ("look-levels", look_levels), ("focus-point", focus),
                     ("bride-plan", bride_plan), ("common-mistakes", mistakes)]:
        (out / f"{name}.svg").write_text(fn(), encoding="utf-8")
    print("ok")
