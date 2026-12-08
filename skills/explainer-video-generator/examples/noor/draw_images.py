A='#d9822b'; INK='#2d2418'; SAND='#f3dcb4'; SKY='#fff3dd'; MIR='#7fb3d5'
def svg(w,h,body): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Readex">{body}</svg>'
def t(x,y,s,txt,fill=INK,w=700,anchor='middle'): return f'<text x="{x}" y="{y}" font-size="{s}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}" direction="rtl" unicode-bidi="embed">{txt}</text>'
# 1 hook: desert, sun, mirror rows, tower
b=f'<rect width="600" height="600" fill="{SKY}"/><circle cx="440" cy="130" r="70" fill="#f6b73c"/>'
for k in range(8):
    import math; a=k*math.pi/4; b+=f'<line x1="{440+90*math.cos(a)}" y1="{130+90*math.sin(a)}" x2="{440+115*math.cos(a)}" y2="{130+115*math.sin(a)}" stroke="#f6b73c" stroke-width="10" stroke-linecap="round"/>'
b+=f'<path d="M0 330 Q150 290 300 320 T600 310 V600 H0Z" fill="{SAND}"/>'
for r in range(5):
    y=360+r*48; n=6+r; sp=600/n
    for c in range(n): x=c*sp+sp*0.15; hh=10+r*4; b+=f'<rect x="{x}" y="{y}" width="{sp*0.7}" height="{hh}" rx="3" fill="{MIR}" stroke="#5a8fb4" stroke-width="2" transform="skewX(-20)"/>'
b+=f'<rect x="120" y="170" width="16" height="160" fill="#8a7a66"/><rect x="108" y="150" width="40" height="34" rx="6" fill="{A}"/>'
open('images/hook.svg','w').write(svg(600,600,b))
# 2 site plan
b=f'<rect width="700" height="420" fill="#fbf1e2"/>'
def block(x,y,w,h,lab,sub,kind):
    s=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#fff" stroke="{A}" stroke-width="4"/>'
    if kind=='trough':
        for r in range(4): s+=f'<line x1="{x+20}" y1="{y+28+r*18}" x2="{x+w-20}" y2="{y+28+r*18}" stroke="{MIR}" stroke-width="8" stroke-linecap="round"/>'
    elif kind=='tower':
        import math
        for r in range(3):
            for c in range(12): a=c*math.pi/6; rr=24+r*16; s+=f'<circle cx="{x+w/2+rr*math.cos(a)}" cy="{y+62+rr*0.55*math.sin(a)}" r="4" fill="{MIR}"/>'
        s+=f'<circle cx="{x+w/2}" cy="{y+62}" r="9" fill="{A}"/>'
    else:
        for r in range(3):
            for c in range(5): s+=f'<rect x="{x+22+c*(w-44)/5}" y="{y+22+r*26}" width="{(w-44)/5-8}" height="18" fill="#3d5a80"/>'
    return s+t(x+w/2,y+h-38,30,lab)+t(x+w/2,y+h-10,22,sub,'#7a6a55',500)
b+=block(360,30,310,170,'نور 1','160 ميغاواط · 2016','trough')+block(30,30,310,170,'نور 2','200 ميغاواط · 2018','trough')
b+=block(360,220,310,170,'نور 3','150 ميغاواط · 2018','tower')+block(30,220,310,170,'نور 4','نحو 70 ميغاواط · 2018','pv')
open('images/site.svg','w').write(svg(700,420,b))
# 3 trough
b=f'<rect width="400" height="440" fill="{SKY}"/><circle cx="320" cy="70" r="40" fill="#f6b73c"/><rect y="330" width="400" height="110" fill="{SAND}"/>'
b+=f'<path d="M70 200 Q200 330 330 200" fill="none" stroke="{MIR}" stroke-width="16" stroke-linecap="round"/>'
b+=f'<line x1="70" y1="235" x2="330" y2="235" stroke="{A}" stroke-width="10"/><circle cx="200" cy="235" r="0"/>'
for x in (110,200,290): b+=f'<line x1="{x+60}" y1="90" x2="{x}" y2="{262 if x==200 else 240}" stroke="#f6b73c" stroke-width="4" stroke-dasharray="10 8"/>'
b+=f'<line x1="200" y1="300" x2="200" y2="330" stroke="#8a7a66" stroke-width="10"/>'+t(200,395,30,'مرآة مقعّرة')+t(200,290,24,'أنبوب ساخن',A)
open('images/trough.svg','w').write(svg(400,440,b))
# 4 tower
b=f'<rect width="400" height="440" fill="{SKY}"/><circle cx="330" cy="60" r="36" fill="#f6b73c"/><rect y="330" width="400" height="110" fill="{SAND}"/>'
b+=f'<rect x="192" y="110" width="16" height="220" fill="#8a7a66"/><rect x="180" y="86" width="40" height="34" rx="6" fill="{A}"/>'
for x in (50,100,300,350):
    b+=f'<line x1="{x}" y1="318" x2="200" y2="104" stroke="#f6b73c" stroke-width="4" stroke-dasharray="10 8"/><rect x="{x-22}" y="306" width="44" height="12" rx="3" fill="{MIR}" transform="rotate({-15 if x<200 else 15} {x} 312)"/>'
b+=t(200,395,30,'برج ومرايا')+t(228,150,26,'250 م',A,700,'end')
open('images/tower.svg','w').write(svg(400,440,b))
