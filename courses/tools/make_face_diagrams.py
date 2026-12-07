"""Draws the labelled face diagrams of the makeup course (SVG, Arabic + English labels)."""
import sys, pathlib

FONT = "'Noto Naskh Arabic','Amiri','Tahoma','DejaVu Sans',sans-serif"
INK, ACC, SKIN = "#3b2a2a", "#b0306a", "#f6dccb"

def svg(w, h, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-110 0 {w+220} {h}" width="{w+220}" height="{h}" font-family="{FONT}">
<rect x="-110" width="{w+220}" height="{h}" fill="#fffaf6"/>
<text x="{w/2}" y="44" text-anchor="middle" font-size="30" font-weight="bold" fill="{ACC}" direction="rtl">{title}</text>
{body}
<text x="{w+94}" y="{h-12}" text-anchor="start" font-size="13" fill="#9b8b85" direction="rtl">سيدة الجمال · رسم توضيحي</text>
</svg>'''

def label(px, py, tx, ty, ar, en, side):
    """Leader line from point (px,py) to a label at (tx,ty); side 'L' puts text left of tx, 'R' right."""
    anchor = "end" if side == "L" else "start"
    ar_anchor = "start" if side == "L" else "end"   # direction=rtl flips start/end
    ex = tx + (8 if side == "L" else -8)
    return (f'<circle cx="{px}" cy="{py}" r="5" fill="{ACC}"/>'
            f'<polyline points="{px},{py} {ex},{ty} " fill="none" stroke="{ACC}" stroke-width="1.6"/>'
            f'<text x="{tx}" y="{ty}" text-anchor="{ar_anchor}" font-size="21" font-weight="bold" fill="{INK}" direction="rtl">{ar}</text>'
            f'<text x="{tx}" y="{ty+21}" text-anchor="{anchor}" font-size="15" fill="#7a6660" direction="ltr">{en}</text>')

def lips():
    b = f'''<rect x="140" y="80" width="520" height="420" rx="40" fill="{SKIN}"/>
<path d="M352,118 C360,96 440,96 448,118 C470,124 486,138 470,150 C452,140 430,146 400,150 C370,146 348,140 330,150 C314,138 330,124 352,118Z" fill="#e8bfa8"/>
<ellipse cx="368" cy="140" rx="14" ry="7" fill="#9c6b5a"/><ellipse cx="432" cy="140" rx="14" ry="7" fill="#9c6b5a"/>
<path d="M372,155 C366,200 364,235 366,262" stroke="#d9a58e" stroke-width="5" fill="none"/>
<path d="M428,155 C434,200 436,235 434,262" stroke="#d9a58e" stroke-width="5" fill="none"/>
<path d="M386,165 C390,210 396,240 400,272 C404,240 410,210 414,165Z" fill="#edc6b2"/>
<path d="M220,330 C280,300 330,262 368,262 C384,262 392,276 400,278 C408,276 416,262 432,262 C470,262 520,300 580,330 C520,342 460,340 400,352 C340,340 280,342 220,330Z" fill="#c2405d"/>
<path d="M220,330 C280,342 340,340 400,352 C460,340 520,342 580,330 C540,404 470,432 400,434 C330,432 260,404 220,330Z" fill="#d45a72"/>
<path d="M220,330 C280,300 330,262 368,262 C384,262 392,276 400,278 C408,276 416,262 432,262 C470,262 520,300 580,330" stroke="#f3d6c8" stroke-width="3" fill="none"/>
<ellipse cx="400" cy="395" rx="60" ry="10" fill="#fff" opacity=".25"/>'''
    b += label(400, 276, 120, 250, "قوس كيوبيد", "Cupid's bow", "L")
    b += label(368, 262, 120, 330, "قمّة القوس", "Peak of the bow", "L")
    b += label(400, 215, 690, 200, "الميزاب (النُّثرة)", "Philtrum", "R")
    b += label(432, 210, 690, 270, "عمود الميزاب", "Philtral column", "R")
    b += label(520, 302, 690, 340, "حافة الشفة", "Vermilion border", "R")
    b += label(400, 346, 690, 410, "الدرنة (حبة الشفة)", "Tubercle", "R")
    b += label(222, 330, 120, 410, "زاوية الفم", "Mouth corner", "L")
    b += label(400, 410, 400, 540, "الشفة السفلى", "Lower lip", "L")
    b += label(400, 150, 120, 150, "قاعدة الأنف", "Base of the nose", "L")
    return svg(800, 600, "خريطة الشفتين", b)

def eye():
    b = f'''<rect x="120" y="80" width="560" height="420" rx="40" fill="{SKIN}"/>
<path d="M190,170 C280,120 470,110 610,175 C560,160 470,150 300,175 C250,182 215,182 190,170Z" fill="#5a3b2e"/>
<path d="M230,215 C300,180 500,175 590,235 C520,215 330,205 230,215Z" fill="#f3dccc"/>
<path d="M240,262 C320,215 470,210 575,265" stroke="#b9826d" stroke-width="4" fill="none"/>
<path d="M240,315 C320,250 480,245 575,300 C490,355 330,365 240,315Z" fill="#fff"/>
<circle cx="410" cy="305" r="42" fill="#6b4a2f"/><circle cx="410" cy="305" r="17" fill="#1b1210"/><circle cx="423" cy="292" r="7" fill="#fff"/>
<path d="M240,315 C320,250 480,245 575,300" stroke="#1b1210" stroke-width="5" fill="none"/>
<path d="M240,315 C330,365 490,355 575,300" stroke="#c98f7c" stroke-width="3" fill="none"/>
<path d="M255,330 C340,382 490,372 565,318" stroke="#e7b4a2" stroke-width="2" fill="none" stroke-dasharray="6 5"/>'''
    for i in range(14):
        x = 270 + i*22; y = 262 + abs(i-6.5)**1.6*0.55
        b += f'<line x1="{x}" y1="{y}" x2="{x+4}" y2="{y-20}" stroke="#1b1210" stroke-width="2"/>'
    b += label(470, 195, 710, 150, "عظم الحاجب", "Brow bone", "R")
    b += label(520, 248, 710, 225, "ثنية الجفن", "Crease", "R")
    b += label(470, 268, 710, 295, "الجفن المتحرك", "Mobile lid", "R")
    b += label(575, 300, 710, 365, "اللِّحاظ (الزاوية الخارجية)", "Outer corner · lateral canthus", "R")
    b += label(242, 315, 95, 305, "المُوق (الزاوية الداخلية)", "Inner corner · medial canthus", "L")
    b += label(330, 268, 95, 220, "خط الرموش", "Lash line", "L")
    b += label(330, 343, 95, 385, "الخط المائي", "Waterline", "L")
    b += label(470, 372, 470, 545, "الجفن السفلي", "Lower lid", "L")
    b += label(395, 290, 95, 455, "القزحية", "Iris", "L")
    return svg(800, 600, "خريطة العين", b)

def brows():
    b = f'''<rect x="120" y="70" width="560" height="480" rx="40" fill="{SKIN}"/>
<path d="M200,165 C230,120 300,108 365,135 C368,145 368,152 365,158 C300,140 250,150 210,175Z" fill="#5a3b2e"/>
<path d="M600,165 C570,120 500,108 435,135 C432,145 432,152 435,158 C500,140 550,150 590,175Z" fill="#5a3b2e"/>
<path d="M215,230 C250,205 330,205 360,232 C330,250 250,252 215,230Z" fill="#fff" stroke="#1b1210" stroke-width="3"/>
<path d="M440,232 C470,205 550,205 585,230 C550,252 470,250 440,232Z" fill="#fff" stroke="#1b1210" stroke-width="3"/>
<circle cx="288" cy="229" r="15" fill="#6b4a2f"/><circle cx="512" cy="229" r="15" fill="#6b4a2f"/>
<path d="M385,170 C380,260 372,330 362,370" stroke="#d9a58e" stroke-width="4" fill="none"/>
<path d="M415,170 C420,260 428,330 438,370" stroke="#d9a58e" stroke-width="4" fill="none"/>
<path d="M362,370 C340,385 345,410 372,410 C385,420 415,420 428,410 C455,410 460,385 438,370" fill="#ecc3ad" stroke="#c98f7c" stroke-width="3"/>
<ellipse cx="400" cy="392" rx="22" ry="16" fill="#f7d8c8"/>'''
    # three-line rule (right side of the face, viewer's left)
    b += '<g stroke="#2f7a8a" stroke-width="2" stroke-dasharray="7 6">'
    b += '<line x1="356" y1="395" x2="356" y2="110"/><line x1="356" y1="395" x2="270" y2="100"/><line x1="356" y1="395" x2="160" y2="160"/></g>'
    b += '<text x="400" y="580" font-size="17" fill="#2f7a8a" direction="rtl" text-anchor="middle">الخطوط المتقطعة: قاعدة الخطوط الثلاثة (البداية، القوس، النهاية)</text>'
    b += label(362, 150, 120, 110, "رأس الحاجب", "Brow head", "L")
    b += label(285, 118, 120, 300, "قوس الحاجب", "Arch", "L")
    b += label(208, 170, 120, 395, "ذيل الحاجب", "Tail", "L")
    b += label(400, 150, 705, 120, "ما بين الحاجبين", "Glabella", "R")
    b += label(400, 210, 705, 200, "جسر الأنف", "Nasal bridge", "R")
    b += label(418, 300, 705, 280, "ظهر الأنف", "Nasal dorsum", "R")
    b += label(400, 392, 705, 360, "أرنبة الأنف", "Nasal tip", "R")
    b += label(446, 392, 705, 440, "جناح الأنف", "Ala (nostril wing)", "R")
    return svg(800, 600, "الحاجبان والأنف", b)

def face():
    b = f'''<path d="M400,90 C520,90 580,180 580,300 C580,420 500,520 400,535 C300,520 220,420 220,300 C220,180 280,90 400,90Z" fill="{SKIN}" stroke="#c98f7c" stroke-width="3"/>
<path d="M350,532 L345,600 M450,532 L455,600" stroke="#c98f7c" stroke-width="3"/>
<path d="M280,610 C320,590 360,600 400,605 C440,600 480,590 520,610" stroke="#c98f7c" stroke-width="3" fill="none"/>
<path d="M290,235 C315,222 345,222 365,236 C345,248 315,248 290,235Z M435,236 C455,222 485,222 510,235 C485,248 455,248 435,236Z" fill="#fff" stroke="#3b2a2a" stroke-width="2"/>
<path d="M285,205 C310,190 345,190 368,200 M432,200 C455,190 490,190 515,205" stroke="#5a3b2e" stroke-width="7" fill="none" stroke-linecap="round"/>
<path d="M392,250 C388,300 380,330 375,345 C390,355 410,355 425,345 C420,330 412,300 408,250" fill="none" stroke="#c98f7c" stroke-width="3"/>
<path d="M350,420 C375,405 390,410 400,413 C410,410 425,405 450,420 C425,440 375,440 350,420Z" fill="#c2405d"/>
<ellipse cx="300" cy="350" rx="38" ry="28" fill="#e98a95" opacity=".45"/><ellipse cx="500" cy="350" rx="38" ry="28" fill="#e98a95" opacity=".45"/>
<path d="M255,318 C290,290 330,285 355,292" stroke="#fff" stroke-width="9" opacity=".8" fill="none" stroke-linecap="round"/>
<path d="M545,318 C510,290 470,285 445,292" stroke="#fff" stroke-width="9" opacity=".8" fill="none" stroke-linecap="round"/>
<path d="M245,360 C275,385 305,400 330,405" stroke="#b07a66" stroke-width="7" opacity=".45" fill="none" stroke-linecap="round"/>'''
    b += label(400, 140, 110, 125, "الجبهة", "Forehead", "L")
    b += label(238, 220, 110, 200, "الصُّدغ", "Temple", "L")
    b += label(275, 305, 110, 280, "عظم الوجنة", "Cheekbone", "L")
    b += label(300, 350, 110, 350, "تفاحة الخد", "Apple of the cheek", "L")
    b += label(285, 392, 110, 420, "تجويف الخد", "Cheek hollow", "L")
    b += label(540, 430, 690, 420, "خط الفك", "Jawline", "R")
    b += label(400, 505, 690, 500, "الذقن", "Chin", "R")
    b += label(452, 570, 690, 565, "العنق", "Neck", "R")
    b += label(500, 607, 690, 630, "عظم الترقوة", "Collarbone", "R")
    b += label(400, 418, 690, 300, "الشفتان", "Lips", "R")
    return svg(800, 700, "خريطة الوجه", b)

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in [("lips", lips), ("eye", eye), ("brows-nose", brows), ("face-map", face)]:
        (out / f"{name}.svg").write_text(fn(), encoding="utf-8")
        print("wrote", out / f"{name}.svg")
