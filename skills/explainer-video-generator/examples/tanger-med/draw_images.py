SEA='#9fd0ec'; LAND='#f1e3c8'; COAST='#c9a96e'; A='#0e6ba8'; INK='#10263a'; RED='#e05a5a'
W,H=1080,1920
def svg(b): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Readex">{b}</svg>'
def t(x,y,s,txt,fill=INK,w=700,op=1): return f'<text x="{x}" y="{y}" font-size="{s}" font-weight="{w}" fill="{fill}" fill-opacity="{op}" text-anchor="middle" direction="rtl" unicode-bidi="embed">{txt}</text>'
# MAP: Spain top, Strait ~y 830-930, Morocco bottom
b=f'<rect width="{W}" height="{H}" fill="{SEA}"/>'
b+=f'<path d="M0 0 H{W} V690 Q960 720 880 700 Q760 740 660 790 Q600 822 560 820 Q500 815 450 784 Q330 730 200 744 Q100 752 0 730Z" fill="{LAND}" stroke="{COAST}" stroke-width="6"/>'
b+=f'<path d="M0 {H} H{W} V1060 Q960 1040 880 1062 Q760 1010 680 996 Q610 990 575 975 Q545 966 515 984 Q430 1010 320 1012 Q170 1020 0 1060Z" fill="{LAND}" stroke="{RED}" stroke-width="8"/>'
b+=f'<path d="M-20 900 C250 900 420 906 560 900 S880 890 1100 894" fill="none" stroke="{A}" stroke-width="9" stroke-dasharray="28 18"/>'
for x in (300,820): b+=f'<path d="M{x-40} 884 h80 l-14 30 h-52z" fill="{INK}"/><rect x="{x-14}" y="860" width="28" height="24" fill="{RED}"/>'
b+=t(950,640,46,'إسبانيا')
b+=t(160,850,34,'المحيط الأطلسي',A,700,0.9)+t(900,960,34,'البحر المتوسط',A,700,0.9)
b+=t(950,1130,50,'المغرب')
open('images/map_v.svg','w').write(svg(b))
def port(n,label):
    b=f'<rect width="{W}" height="{H}" fill="#cfe9f7"/><rect y="760" width="{W}" height="300" fill="{SEA}"/><rect y="1060" width="{W}" height="860" fill="{LAND}"/><line x1="0" y1="1060" x2="{W}" y2="1060" stroke="{COAST}" stroke-width="8"/>'
    xs=[540] if n==1 else [160,400,640,880]; cw=170 if n==1 else 150
    for x in xs:
        b+=f'<rect x="{x-cw/2}" y="960" width="{cw}" height="100" fill="#d8dee6" stroke="{INK}" stroke-width="4"/>'
        for r in range(3):
            for k in range(3): b+=f'<rect x="{x-cw/2+10+k*(cw-20)/3}" y="{1090+r*40}" width="{(cw-20)/3-8}" height="32" fill="{["#e05a5a","#0e6ba8","#f2a541"][(k+r)%3]}"/>'
        b+=f'<path d="M{x-30} 1060 V700 H{x+70} M{x+30} 1060 V700" stroke="{RED}" stroke-width="12" fill="none"/>'
    ships=[(540,820,320)] if n==1 else [(250,800,260),(760,780,300),(520,880,280)]
    for x,y,w in ships: b+=f'<path d="M{x-w/2} {y} h{w} l-30 56 h-{w-60}z" fill="{INK}"/>'+''.join(f'<rect x="{x-w/2+30+k*44}" y="{y-34}" width="38" height="32" fill="{["#e05a5a","#0e6ba8","#f2a541"][k%3]}"/>' for k in range(int((w-60)/44)))
    return svg(f'<rect width="{W}" height="{H}" fill="{LAND}"/><g transform="translate(0,110)">{b}</g>')
open('images/then_v.svg','w').write(port(1,'محطة حاويات وحدة'))
open('images/now_v.svg','w').write(port(4,'4 محطات حاويات'))
