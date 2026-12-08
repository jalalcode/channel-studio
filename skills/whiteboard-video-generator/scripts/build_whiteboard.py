#!/usr/bin/env python3
"""Whiteboard (doodle) video -> HyperFrames composition.

    python3 build_whiteboard.py spec.json outdir [--gsap node_modules/gsap/dist]

spec.json:
  w, h, duration          output size (default 1920x1080) and length in seconds
  board: [W, H]           board size in board units (e.g. 3840x2160 = four 1920x1080 chapters)
  camera: [{t, d, x, y, w}]   at time t, move over d seconds to show the board rect
                              (x, y, width w); height follows the aspect ratio
  items: drawn in order; each has t (start) and d (duration) and one of:
      path: "M ... "            any SVG path with absolute commands
      circle: [cx, cy, r]
      gear: [cx, cy, r, teeth]
      text: "...", x, y, size, anchor (start|middle|end), dir (rtl|ltr), weight
    common: color, width (stroke), fill (colour faded in after the stroke)
  captions: [{t, d, text}]
  hand: true (default) shows a hand holding the marker that follows each stroke
"""
import json, os, re, shutil, sys, html

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', '..', 'explainer-video-generator', 'assets', 'fonts')


def circle_d(cx, cy, r):
    return f'M{cx + r} {cy} A{r} {r} 0 1 1 {cx - r} {cy} A{r} {r} 0 1 1 {cx + r} {cy}'


def gear_d(cx, cy, r, n):
    import math
    pts, ri, ro = [], r * 0.82, r
    for i in range(n):
        a0 = 2 * math.pi * i / n
        for k, rad in ((0, ri), (0.18, ri), (0.28, ro), (0.62, ro), (0.72, ri)):
            a = a0 + k * 2 * math.pi / n
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    pts.append(pts[0])
    return 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)


def ends(d):
    nums = [float(v) for v in re.findall(r'-?\d+(?:\.\d+)?', d)]
    start = (nums[0], nums[1])
    end = start if d.strip().upper().endswith('Z') else (nums[-2], nums[-1])
    return start, end


HAND = '''<g id="hand"><g id="pen"><g transform="rotate(-35)">
<rect x="-46" y="150" width="120" height="900" rx="30" fill="#3d6fb6"/>
<ellipse cx="14" cy="150" rx="62" ry="52" fill="#f1c7a3" stroke="#b98a66" stroke-width="4"/>
<rect x="-14" y="26" width="28" height="170" rx="6" fill="#2b2b2b"/>
<rect x="-14" y="150" width="28" height="22" fill="#c0392b"/>
<path d="M0 0 L-12 28 L12 28 Z" fill="#111"/>
<path d="M-40 120 Q-62 150 -36 176" fill="none" stroke="#b98a66" stroke-width="5"/>
<ellipse cx="-30" cy="128" rx="20" ry="16" fill="#f1c7a3" stroke="#b98a66" stroke-width="4"/>
</g></g></g>'''


def build(spec_path, out, gsapdir):
    S = json.load(open(spec_path, encoding='utf-8'))
    W, H = S.get('w', 1920), S.get('h', 1080)
    BW, BH = S.get('board', [W, H])
    dur = S['duration']
    os.makedirs(os.path.join(out, 'assets', 'fonts'), exist_ok=True)
    for f in os.listdir(FONTS):
        shutil.copy(os.path.join(FONTS, f), os.path.join(out, 'assets', 'fonts', f))
    for f in ('gsap.min.js', 'MotionPathPlugin.min.js'):
        shutil.copy(os.path.join(gsapdir, f), os.path.join(out, 'assets', f))

    svg, defs, js = [], [], []
    hand = S.get('hand', True)
    pos = None  # marker position (board units)
    busy = 0.0  # time the hand's last tween ends

    def hop(to, t):
        nonlocal pos
        if not hand:
            return
        gap = min(0.18, t - busy)
        if pos is None:
            js.append(f'tl.set("#hand",{{x:{to[0]},y:{to[1]}}},0);')
        elif pos != to and gap > 0.02:
            js.append(f'tl.fromTo("#hand",{{x:{pos[0]},y:{pos[1]}}},'
                      f'{{x:{to[0]},y:{to[1]},duration:{gap - 0.01:.2f},ease:"power1.inOut",immediateRender:false}},{t - gap:.2f});')
        elif pos != to:
            js.append(f'tl.set("#hand",{{x:{to[0]},y:{to[1]}}},{t});')
        pos = to

    for i, it in enumerate(S['items']):
        iid, t, d = f'i{i}', it['t'], it['d']
        col, sw = it.get('color', '#1b1b1b'), it.get('width', 8)
        if 'text' in it:
            size, x, y = it.get('size', 60), it['x'], it['y']
            anchor, rtl = it.get('anchor', 'middle'), it.get('dir', 'rtl') == 'rtl'
            tw = it.get('tw', size * 0.62 * len(it['text'])) + size * 0.5
            pad = size * 0.25
            left = {'start': x - tw + pad if rtl else x - pad, 'middle': x - tw / 2, 'end': x - pad if rtl else x - tw + pad}[anchor]
            right = left + tw
            top = y - size * 1.05
            defs.append(f'<clipPath id="c{iid}"><rect id="r{iid}" x="{right}" y="{top}" width="0" height="{size * 1.5}"/></clipPath>')
            svg.append(f'<text clip-path="url(#c{iid})" x="{x}" y="{y}" font-size="{size}" fill="{col}" '
                       f'text-anchor="{anchor}" direction="{"rtl" if rtl else "ltr"}" font-weight="{it.get("weight", 700)}">'
                       f'{html.escape(it["text"])}</text>')
            a, b = (right, left) if rtl else (left, right)
            if not rtl:
                js.append(f'tl.set("#r{iid}",{{attr:{{x:{left}}}}},0);')
                js.append(f'tl.to("#r{iid}",{{attr:{{width:{tw}}},duration:{d},ease:"none"}},{t});')
            else:
                js.append(f'tl.to("#r{iid}",{{attr:{{x:{left},width:{tw}}},duration:{d},ease:"none"}},{t});')
            yb = y - size * 0.3
            hop((round(a), round(yb)), t)
            if hand:
                js.append(f'tl.fromTo("#hand",{{x:{a:.0f},y:{yb:.0f}}},{{x:{b:.0f},y:{yb:.0f},duration:{d},ease:"none",immediateRender:false}},{t});')
                js.append(f'tl.fromTo("#pen",{{y:0}},{{y:-16,duration:{d / 8:.3f},yoyo:true,repeat:7,ease:"sine.inOut",immediateRender:false}},{t});')
                pos = (round(b), round(yb)); busy = t + d
            continue
        dpath = it.get('path') or (circle_d(*it['circle']) if 'circle' in it else gear_d(*it['gear']))
        fill = it.get('fill')
        if fill:
            svg.append(f'<path id="f{iid}" d="{dpath}" fill="{fill}" opacity="0" stroke="none"/>')
            js.append(f'tl.to("#f{iid}",{{opacity:0.55,duration:0.35}},{t + d:.2f});')
        svg.append(f'<path id="{iid}" d="{dpath}" pathLength="1" stroke="{col}" stroke-width="{sw}" fill="none" '
                   f'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1 2" stroke-dashoffset="1.5"/>')
        js.append(f'tl.fromTo("#{iid}",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:{d},ease:"none",immediateRender:false}},{t});')
        s0, e0 = ends(dpath)
        hop(s0, t)
        if hand:
            js.append(f'tl.to("#hand",{{motionPath:{{path:"#{iid}"}},duration:{d},ease:"none",immediateRender:false}},{t});')
            pos = e0; busy = t + d

    if hand and pos:  # leave the board at the end
        last = max(it['t'] + it['d'] for it in S['items'])
        js.append(f'tl.fromTo("#hand",{{x:{pos[0]},y:{pos[1]}}},{{x:{BW + 400},y:{BH + 400},duration:0.4,immediateRender:false}},{last + 0.02:.2f});')

    cam = S.get('camera', [{'t': 0, 'd': 0, 'x': 0, 'y': 0, 'w': W}])
    for k, c in enumerate(cam):
        s = W / c['w']
        props = f'x:{-c["x"] * s:.1f},y:{-c["y"] * s:.1f},scale:{s:.4f}'
        if k == 0:
            js.insert(0, f'tl.set("#cam",{{{props}}},0);')
        else:
            p = cam[k - 1]; ps = W / p['w']
            js.append(f'tl.fromTo("#cam",{{x:{-p["x"] * ps:.1f},y:{-p["y"] * ps:.1f},scale:{ps:.4f}}},'
                      f'{{{props},duration:{c["d"]},ease:"power2.inOut",immediateRender:false}},{c["t"]});')

    caps = []
    for k, c in enumerate(S.get('captions', [])):
        caps.append(f'<div class="clip cap" id="cap{k}" data-start="{c["t"]}" data-duration="{c["d"]}">'
                    f'<span>{html.escape(c["text"])}</span></div>')
        js.append(f'tl.fromTo("#cap{k} span",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.3}},{c["t"]});')

    page = f'''<!DOCTYPE html>
<html lang="{S.get("lang", "ar")}"><head><meta charset="utf-8">
<style>@font-face{{font-family:Readex;src:url(assets/fonts/ReadexPro-Medium.ttf);font-weight:500}}
@font-face{{font-family:Readex;src:url(assets/fonts/ReadexPro-Bold.ttf);font-weight:700}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;overflow:hidden;background:#fdfdfb;font-family:Readex,sans-serif}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;
 background:radial-gradient(ellipse at 50% 40%,#ffffff 0%,#f4f4f0 100%)}}
.clip{{position:absolute;inset:0}}
#cam{{position:absolute;left:0;top:0;width:{BW}px;height:{BH}px;transform-origin:0 0}}
#cam svg{{display:block;font-family:Readex,sans-serif}}
.cap{{display:flex;align-items:flex-end;justify-content:center;padding-bottom:{int(H * 0.05)}px;direction:rtl}}
.cap span{{background:#1b1b1bdd;color:#fff;font-size:{int(H * 0.044)}px;font-weight:700;border-radius:18px;padding:10px 34px;max-width:86%;text-align:center}}
</style><script src="assets/gsap.min.js"></script><script src="assets/MotionPathPlugin.min.js"></script></head><body>
<div id="root" data-composition-id="root" data-width="{W}" data-height="{H}" data-fps="30" data-duration="{dur}">
<div class="clip" id="board" data-start="0" data-duration="{dur}"><div id="cam">
<svg width="{BW}" height="{BH}" viewBox="0 0 {BW} {BH}" xmlns="http://www.w3.org/2000/svg">
<defs><filter id="rough" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="2" seed="7"/>
<feDisplacementMap in="SourceGraphic" scale="5"/></filter>{"".join(defs)}</defs>
<g filter="url(#rough)">{"".join(svg)}</g>
{HAND if hand else ""}
</svg></div></div>
{"".join(caps)}
<script>
gsap.registerPlugin(MotionPathPlugin);
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
tl.set({{}}, {{}}, {dur});
window.__timelines = window.__timelines || {{}};
window.__timelines["root"] = tl;
</script></div></body></html>'''
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(page)
    print('wrote', os.path.join(out, 'index.html'))


if __name__ == '__main__':
    a = sys.argv[1:]; g = 'node_modules/gsap/dist'
    if '--gsap' in a:
        k = a.index('--gsap'); g = a[k + 1]; del a[k:k + 2]
    build(a[0], a[1], g)
