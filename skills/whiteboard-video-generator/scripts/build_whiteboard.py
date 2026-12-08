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
      image: "file.png", x, y, w (h optional): a colour illustration on a white background.
             It appears as a pencil sketch drawn by the hand (sketch: share of d, default 0.62),
             then the colour is filled in. Never put Arabic text inside images: use text items.
    common: color, width (stroke), fill (colour faded in after the stroke)
  captions: [{t, d, text}]
  hand: true (default) shows a hand holding the marker that follows each stroke
  hand_image: PNG with transparency (default assets/hand.png, a photographed hand);
              hand_tip: [x, y] pixel of the marker tip in it; hand_scale (default 1.5)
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


def prep_image(src, dst_color, dst_lines):
    """Colour layer (white made transparent) and a pencil line-art layer of an illustration."""
    import numpy as np
    from PIL import Image
    im = np.asarray(Image.open(src).convert('RGB')).astype(float)
    border = np.concatenate([im[0], im[-1], im[:, 0], im[:, -1]])
    bg = np.median(border, 0)
    im = np.clip(im * (255.0 / np.maximum(bg, 1)), 0, 255)          # background -> pure white
    mn = im.min(2)
    a = np.clip((250 - mn) / 45.0, 0, 1)
    Image.fromarray(np.dstack([im, a * 255]).astype(np.uint8)).save(dst_color)
    g = im @ [0.299, 0.587, 0.114]
    gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]; gy[1:-1] = g[2:] - g[:-2]
    edge = np.clip((np.hypot(gx, gy) - 25) / 60.0, 0, 1)
    dark = np.clip((120 - g) / 70.0, 0, 1)
    la = np.maximum(edge * 0.85, dark)
    lines = np.zeros(im.shape[:2] + (4,)); lines[..., :3] = 34; lines[..., 3] = la * 255
    Image.fromarray(lines.astype(np.uint8)).save(dst_lines)
    return im.shape[1], im.shape[0]


def ends(d):
    nums = [float(v) for v in re.findall(r'-?\d+(?:\.\d+)?', d)]
    start = (nums[0], nums[1])
    end = start if d.strip().upper().endswith('Z') else (nums[-2], nums[-1])
    return start, end


HAND = '''<g id="hand"><g id="pen"><g transform="rotate(-40) scale(0.9)">
<defs><linearGradient id="skin" x1="0" x2="1"><stop offset="0" stop-color="#e6ae88"/><stop offset="0.55" stop-color="#f7d2b4"/><stop offset="1" stop-color="#d99d77"/></linearGradient>
<linearGradient id="mbody" x1="0" x2="1"><stop offset="0" stop-color="#cfcfcf"/><stop offset="0.4" stop-color="#ffffff"/><stop offset="1" stop-color="#b5b5b5"/></linearGradient>
<linearGradient id="cuff" x1="0" x2="1"><stop offset="0" stop-color="#e3e6ee"/><stop offset="0.5" stop-color="#ffffff"/><stop offset="1" stop-color="#c3c7d3"/></linearGradient></defs>
<path d="M-30 250 C-38 430 -20 640 -5 900 L140 900 C132 640 125 430 112 230 Z" fill="url(#skin)" stroke="#b47a58" stroke-width="3"/>
<path d="M-22 590 L127 578 L140 900 L-5 900 Z" fill="url(#cuff)" stroke="#9a9fae" stroke-width="3"/>
<path d="M-38 120 C-70 170 -62 250 -20 285 C30 320 110 300 128 235 C140 180 110 125 55 112 Z" fill="url(#skin)" stroke="#b47a58" stroke-width="3"/>
<g transform="rotate(-22)">
<path d="M-5 0 L5 0 L9 22 L-9 22 Z" fill="#111"/>
<rect x="-12" y="22" width="24" height="14" fill="#555"/>
<rect x="-16" y="36" width="32" height="300" rx="7" fill="url(#mbody)" stroke="#7a7a7a" stroke-width="2.5"/>
<rect x="-16" y="200" width="32" height="34" fill="#1b1b1b"/>
<rect x="-16" y="320" width="32" height="30" rx="7" fill="#1b1b1b"/>
</g>
<path d="M-14 62 C-48 58 -66 80 -58 100 C-50 118 -26 118 -6 110" fill="#f4c8a6" stroke="#b47a58" stroke-width="3"/>
<path d="M-6 112 C-46 112 -66 134 -58 154 C-50 172 -24 170 -2 160" fill="#efc09d" stroke="#b47a58" stroke-width="3"/>
<path d="M-12 165 C-48 170 -62 192 -50 210 C-40 224 -16 218 0 208" fill="#eab895" stroke="#b47a58" stroke-width="3"/>
<path d="M30 70 C60 66 84 86 82 116 C80 146 58 166 34 168 C20 168 12 150 18 130" fill="#f7d2b4" stroke="#b47a58" stroke-width="3"/>
<path d="M44 80 C56 80 64 86 68 96" fill="none" stroke="#dfa482" stroke-width="3"/>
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

    svg, defs, js, pics = [], [], [], []
    hand = S.get('hand', True)
    # photo hand (PNG with transparency) if available, else the drawn SVG hand
    himg = S.get('hand_image', os.path.join(HERE, '..', 'assets', 'hand.png'))
    if hand and os.path.exists(himg):
        shutil.copy(himg, os.path.join(out, 'assets', 'hand.png'))
        import struct
        hw, hh = struct.unpack('>II', open(himg, 'rb').read()[16:24])
        tx, ty = S.get('hand_tip', [2, 38])
        sc = S.get('hand_scale', 1.5)
        hand_svg = (f'<g id="hand"><g id="pen"><image href="assets/hand.png" x="{-tx * sc}" y="{-ty * sc}" '
                    f'width="{hw * sc}" height="{hh * sc}" filter="url(#hshadow)"/></g></g>')
    else:
        hand_svg = HAND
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
        if 'image' in it:
            src = it['image'] if os.path.isabs(it['image']) else os.path.join(os.path.dirname(os.path.abspath(spec_path)), it['image'])
            ca, la = f'assets/img{i}_c.png', f'assets/img{i}_l.png'
            iw, ih = prep_image(src, os.path.join(out, ca), os.path.join(out, la))
            x0, y0, w = it['x'], it['y'], it['w']
            h = it.get('h', w * ih / iw)
            d1 = d * it.get('sketch', 0.62); d2 = d - d1
            defs.append(f'<clipPath id="cl{iid}"><rect id="rl{iid}" x="{x0}" y="{y0}" width="0" height="{h}"/></clipPath>'
                        f'<clipPath id="cc{iid}"><rect id="rc{iid}" x="{x0 + w}" y="{y0}" width="0" height="{h}"/></clipPath>')
            pics.append(f'<image href="{ca}" x="{x0}" y="{y0}" width="{w}" height="{h}" clip-path="url(#cc{iid})" preserveAspectRatio="none"/>'
                        f'<image href="{la}" x="{x0}" y="{y0}" width="{w}" height="{h}" clip-path="url(#cl{iid})" preserveAspectRatio="none" opacity="0.9"/>')
            js.append(f'tl.to("#rl{iid}",{{attr:{{width:{w}}},duration:{d1:.2f},ease:"none"}},{t});')
            js.append(f'tl.to("#rc{iid}",{{attr:{{x:{x0},width:{w}}},duration:{d2:.2f},ease:"none"}},{t + d1:.2f});')
            n = max(4, int(w / 80)); m = max(3, int(w / 160))
            zz = [(x0 + w * k / n, y0 + h * (0.12 if k % 2 == 0 else 0.88)) for k in range(n + 1)]
            back = [(x0 + w * (1 - k / m), y0 + h * (0.2 if k % 2 == 0 else 0.8)) for k in range(m + 1)]
            for nm, pts in (('za', zz), ('zb', back)):
                svg.append(f'<path id="{nm}{iid}" d="M' + ' L'.join(f'{a:.0f} {b:.0f}' for a, b in pts) + '" fill="none" stroke="none"/>')
            hop((round(zz[0][0]), round(zz[0][1])), t)
            if hand:
                js.append(f'tl.to("#hand",{{motionPath:{{path:"#za{iid}"}},duration:{d1:.2f},ease:"none",immediateRender:false}},{t});')
                js.append(f'tl.fromTo("#hand",{{x:{zz[-1][0]:.0f},y:{zz[-1][1]:.0f}}},{{x:{back[0][0]:.0f},y:{back[0][1]:.0f},duration:0.01,immediateRender:false}},{t + d1:.2f});')
                js.append(f'tl.to("#hand",{{motionPath:{{path:"#zb{iid}"}},duration:{d2 - 0.02:.2f},ease:"none",immediateRender:false}},{t + d1 + 0.02:.2f});')
                pos = (round(back[-1][0]), round(back[-1][1])); busy = t + d
            continue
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
<feDisplacementMap in="SourceGraphic" scale="5"/></filter><filter id="hshadow" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="-14" dy="12" stdDeviation="10" flood-color="#000" flood-opacity="0.16"/></filter>{"".join(defs)}</defs>
{"".join(pics)}<g filter="url(#rough)">{"".join(svg)}</g>
{hand_svg if hand else ""}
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
