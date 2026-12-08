SEA='#9fd0ec'; LAND='#f1e3c8'; COAST='#c9a96e'; A='#0e6ba8'; INK='#10263a'; RED='#e05a5a'
def svg(w,h,b): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Readex">{b}</svg>'
def t(x,y,s,txt,fill=INK,w=700,anchor='middle',op=1): return f'<text x="{x}" y="{y}" font-size="{s}" font-weight="{w}" fill="{fill}" fill-opacity="{op}" text-anchor="{anchor}" direction="rtl" unicode-bidi="embed">{txt}</text>'
# map 640x560: Spain top, Morocco bottom, strait in the middle
b=f'<rect width="640" height="560" fill="{SEA}"/>'
b+=f'<path d="M0 0 H640 V170 Q560 190 500 180 Q430 200 380 222 Q345 238 330 236 Q300 232 270 214 Q200 190 120 196 Q60 200 0 185Z" fill="{LAND}" stroke="{COAST}" stroke-width="4"/>'
b+=f'<path d="M0 560 H640 V330 Q570 318 520 330 Q450 300 400 292 Q360 288 340 280 Q320 275 300 286 Q250 300 180 300 Q100 306 0 330Z" fill="{LAND}" stroke="{RED}" stroke-width="5"/>'
b+=f'<path d="M-10 258 C150 258 250 262 330 258 S520 250 650 254" fill="none" stroke="{A}" stroke-width="6" stroke-dasharray="18 12"/>'
for x in (200,470): b+=f'<path d="M{x-22} 248 h44 l-8 18 h-28z" fill="{INK}"/><rect x="{x-8}" y="234" width="16" height="14" fill="{RED}"/>'
b+=t(330,90,40,'إسبانيا')+t(330,470,44,'المغرب')+t(95,232,24,'المحيط الأطلسي',A,700,'middle',0.9)+t(560,306,24,'البحر المتوسط',A,700,'middle',0.9)
b+=t(330,140,22,'أوروبا',INK,500,'middle',0.6)+t(330,520,22,'إفريقيا',INK,500,'middle',0.6)
open('images/map.svg','w').write(svg(640,560,b))
# then / now 400x440
def port(n,label):
    b=f'<rect width="400" height="440" fill="{SEA}"/><path d="M0 250 H400 V440 H0Z" fill="{LAND}" stroke="{COAST}" stroke-width="4"/>'
    xs=[200] if n==1 else [62,154,246,338]
    for x in xs:
        b+=f'<rect x="{x-40}" y="200" width="80" height="50" fill="#d8dee6" stroke="{INK}" stroke-width="2"/>'
        for k in range(3): b+=f'<rect x="{x-34+k*24}" y="{262}" width="20" height="14" fill="{["#e05a5a","#0e6ba8","#f2a541"][k]}"/><rect x="{x-34+k*24}" y="280" width="20" height="14" fill="{["#0e6ba8","#f2a541","#e05a5a"][k]}"/>'
        b+=f'<path d="M{x-14} 250 V150 H{x+30} M{x+14} 250 V150" stroke="{RED}" stroke-width="6" fill="none"/>'
    b+=f'<path d="M140 130 h120 l-14 26 h-92z" fill="{INK}"/>' if n==1 else f'<path d="M40 110 h110 l-12 24 h-86z M240 90 h130 l-14 26 h-102z" fill="{INK}"/>'
    return svg(400,440,b+t(200,395,34,label))
open('images/then.svg','w').write(port(1,'محطة حاويات وحدة'))
open('images/now.svg','w').write(port(4,'4 محطات حاويات'))
