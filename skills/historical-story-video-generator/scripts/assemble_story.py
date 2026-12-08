#!/usr/bin/env python3
"""Join AI-generated story clips (e.g. from Gemini/Veo) into one vertical story video (HyperFrames).

    python3 assemble_story.py story.json outdir [--gsap node_modules/gsap/dist/gsap.min.js]

story.json:
  title, sub          title shown over the first scene, and its small line
  label               small badge on every scene (default "مشهد تمثيلي")
  xfade               crossfade between clips in seconds (default 0.6)
  music, music_volume optional music file under the clips' own sound
  scenes: [{clip, dur, start (trim in the file), text, hl: [words], volume}]
          or, with no video model, a still: {image, dur, text, hl, move (in|out|left|right),
          fx: [candle, fire, dust, sun, rain]}  -> slow camera move plus light effects
  bed                 true: generate a quiet dark music bed (crackle under fire scenes)
  end: {title, sub, dur}
"""
import json, os, shutil, sys, html, random, wave

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', '..', 'explainer-video-generator', 'assets', 'fonts')


def fx_html(k, fx, t, d, js, rng):
    """Light effects over a still image; all motion is precomputed (deterministic)."""
    h = []
    if 'candle' in fx or 'fire' in fx:
        col = '255,120,30' if 'fire' in fx else '255,190,110'
        h.append(f'<div class="glow" id="gl{k}" style="background:radial-gradient(ellipse at 50% 70%,rgba({col},.6),rgba({col},0) 70%)"></div>')
        vals = [round(rng.uniform(0.55, 1.0), 2) for _ in range(int(d / 0.15))]
        js.append(f'tl.fromTo("#gl{k}",{{opacity:{vals[0]}}},{{keyframes:{{opacity:{vals}}},duration:{d:.2f},ease:"none",immediateRender:false}},{t:.2f});')
    if 'fire' in fx:
        for e in range(34):
            x = rng.uniform(150, 930); dd = rng.uniform(1.6, 2.8); st = t + rng.uniform(0, max(0.1, d - dd))
            sz = rng.uniform(7, 15)
            h.append(f'<div class="ember" id="em{k}_{e}" style="left:{x:.0f}px;width:{sz:.0f}px;height:{sz:.0f}px"></div>')
            js.append(f'tl.fromTo("#em{k}_{e}",{{y:0,x:0,opacity:0}},{{keyframes:[{{opacity:1,duration:0.2}},{{y:-{rng.uniform(500, 900):.0f},x:{rng.uniform(-120, 120):.0f},opacity:0,duration:{dd - 0.2:.2f},ease:"power1.out"}}],immediateRender:false}},{st:.2f});')
    if 'dust' in fx or 'sun' in fx:
        for e in range(26):
            x, y = rng.uniform(100, 980), rng.uniform(300, 1700); sz = rng.uniform(3, 7)
            h.append(f'<div class="dust" id="du{k}_{e}" style="left:{x:.0f}px;top:{y:.0f}px;width:{sz:.0f}px;height:{sz:.0f}px"></div>')
            js.append(f'tl.fromTo("#du{k}_{e}",{{x:0,y:0,opacity:{rng.uniform(.2, .7):.2f}}},{{x:{rng.uniform(-60, 60):.0f},y:{rng.uniform(-120, 40):.0f},duration:{d:.2f},ease:"sine.inOut",immediateRender:false}},{t:.2f});')
    if 'sun' in fx:
        h.append(f'<div class="rays" id="ra{k}"></div>')
        js.append(f'tl.fromTo("#ra{k}",{{opacity:.35}},{{opacity:.7,duration:{d / 2:.2f},yoyo:true,repeat:1,ease:"sine.inOut",immediateRender:false}},{t:.2f});')
    if 'rain' in fx:
        h.append(f'<div class="rain" id="rn{k}"></div>')
        js.append(f'tl.fromTo("#rn{k}",{{backgroundPosition:"0px 0px"}},{{backgroundPosition:"-{int(d * 120)}px {int(d * 900)}px",duration:{d:.2f},ease:"none",immediateRender:false}},{t:.2f});')
    return ''.join(h)


def make_bed(path, total, fire_spans):
    import numpy as np
    SR = 44100; n = int(total * SR); t = np.arange(n) / SR
    rng = np.random.default_rng(3)
    f0 = 73.42
    bed = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in [(f0, .5, 0), (f0 * 1.5, .3, 1), (f0 * 2, .2, 2), (f0 * 3, .05, 3)])
    bed *= .55 + .45 * np.sin(2 * np.pi * t / 9) ** 2
    out = bed * .07 + np.convolve(rng.standard_normal(n), np.ones(80) / 80, 'same') * .02
    for a, b in fire_spans:                      # crackle: sparse clicks through a soft envelope
        i, j = int(a * SR), min(n, int(b * SR))
        cr = (rng.random(j - i) < 0.0015) * rng.uniform(-1, 1, j - i)
        cr = np.convolve(cr, np.exp(-np.arange(200) / 30), 'same') * .25
        env = np.minimum(1, np.minimum((t[i:j] - a) / .5, (b - t[i:j]) / .5).clip(0))
        out[i:j] += cr * env + np.convolve(rng.standard_normal(j - i), np.ones(20) / 20, 'same') * .03 * env
    out *= np.minimum(1, np.minimum(t / 1.5, (total - t) / 2).clip(0))
    pcm = (np.tanh(out * 1.2) * 0.9 * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


def build(spec_path, out, gsap):
    S = json.load(open(spec_path, encoding='utf-8'))
    base = os.path.dirname(os.path.abspath(spec_path))
    os.makedirs(os.path.join(out, 'assets', 'fonts'), exist_ok=True)
    for f in os.listdir(FONTS):
        shutil.copy(os.path.join(FONTS, f), os.path.join(out, 'assets', 'fonts', f))
    shutil.copy(gsap, os.path.join(out, 'assets', 'gsap.min.js'))
    xf = S.get('xfade', 0.6)
    els, js, t = [], [], 0.0
    rng = random.Random(5); fire_spans = []
    for k, sc in enumerate(S['scenes']):
        key = 'clip' if 'clip' in sc else 'image'
        src = sc[key] if os.path.isabs(sc[key]) else os.path.join(base, sc[key])
        name = f'assets/{key}{k}{os.path.splitext(src)[1]}'
        shutil.copy(src, os.path.join(out, name))
        d = sc['dur']
        vol = sc.get('volume', 1)
        if key == 'image':
            mv = sc.get('move', 'in')
            a, b = {'in': ('scale:1.04,x:0', 'scale:1.18,x:0'), 'out': ('scale:1.2,x:0', 'scale:1.05,x:0'),
                    'left': ('scale:1.16,x:50', 'scale:1.16,x:-50'), 'right': ('scale:1.16,x:-50', 'scale:1.16,x:50')}[mv]
            els.append(f'<div class="scene" id="sc{k}"><img class="still" id="v{k}" src="{name}">'
                       f'{fx_html(k, sc.get("fx", []), t, d, js, rng)}</div>')
            js.append(f'tl.fromTo("#v{k}",{{{a}}},{{{b},duration:{d:.2f},ease:"none",immediateRender:false}},{t:.2f});')
            if 'fire' in sc.get('fx', []): fire_spans.append((t, t + d))
            if k:
                js.append(f'tl.fromTo("#sc{k}",{{opacity:0}},{{opacity:1,duration:{xf},ease:"none"}},{t:.2f});')
            else:
                js.append('tl.set("#sc0",{opacity:1},0);')
            js.append(f'tl.set("#sc{k}",{{opacity:0}},{t + d:.2f});')
        else:
          els.append(f'<div class="scene" id="sc{k}">'
                   f'<video id="v{k}" src="{name}" data-start="{t:.2f}" data-duration="{d:.2f}" '
                   f'data-media-start="{sc.get("start", 0)}" data-volume="{vol}" data-fade-in="{xf}" data-fade-out="{xf}" '
                   f'data-has-audio="true" playsinline></video></div>')
        if key == 'image':
            pass
        elif k:
            js.append(f'tl.fromTo("#sc{k}",{{opacity:0}},{{opacity:1,duration:{xf},ease:"none"}},{t:.2f});')
        else:
            js.append('tl.set("#sc0",{opacity:1},0);')
        if key == 'clip':
            js.append(f'tl.set("#sc{k}",{{opacity:0}},{t + d:.2f});')
            js.append(f'tl.fromTo("#v{k}",{{scale:1.0}},{{scale:1.07,duration:{d:.2f},ease:"none"}},{t:.2f});')
        if sc.get('text'):
            words = sc['text'].split()
            hl = set(sc.get('hl', []))
            spans = ' '.join(f'<span class="{"hl" if w.strip("…،.!؟") in hl or w in hl else ""}">{html.escape(w)}</span>'
                             for w in words)
            c0 = t + (0.9 if k == 0 else xf + 0.2)
            cd = d - (c0 - t) - 0.3
            els.append(f'<div class="clip cap" id="cap{k}" data-start="{c0:.2f}" data-duration="{cd:.2f}"><div class="ctext">{spans}</div></div>')
            js.append(f'tl.fromTo("#cap{k} .ctext",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.5,ease:"power2.out"}},{c0:.2f});')
            js.append(f'tl.fromTo("#cap{k} .hl",{{color:"#ffffff"}},{{color:"#f5c542",duration:0.4}},{c0 + 0.6:.2f});')
        t += d - xf
    t += xf
    total = t
    if S.get('title'):
        els.append(f'<div class="clip" id="title" data-start="0.2" data-duration="3.4"><div class="tbox">'
                   f'<div class="tt">{html.escape(S["title"])}</div><div class="ts">{html.escape(S.get("sub", ""))}</div></div></div>')
        js.append('tl.fromTo("#title .tbox",{opacity:0,scale:1.08},{opacity:1,scale:1,duration:0.8,ease:"power2.out"},0.2);')
        js.append('tl.to("#title .tbox",{opacity:0,duration:0.5},3.0);')
    lab = S.get('label', 'مشهد تمثيلي')
    els.append(f'<div class="clip" id="badge" data-start="0" data-duration="{total:.2f}"><span>{html.escape(lab)}</span></div>')
    end = S.get('end')
    if end:
        ed = end.get('dur', 3.5)
        els.append(f'<div class="clip" id="end" data-start="{total - 0.4:.2f}" data-duration="{ed + 0.4:.2f}"><div class="ebox">'
                   f'<div class="et">{html.escape(end["title"])}</div><div class="es">{html.escape(end.get("sub", ""))}</div></div></div>')
        js.append(f'tl.fromTo("#end",{{opacity:0}},{{opacity:1,duration:0.6}},{total - 0.4:.2f});')
        js.append(f'tl.fromTo("#end .ebox",{{y:40}},{{y:0,duration:0.8,ease:"power2.out"}},{total - 0.2:.2f});')
        total += ed
    if S.get('bed'):
        make_bed(os.path.join(out, 'assets', 'bed.wav'), total, fire_spans)
        els.append(f'<audio id="bed" src="assets/bed.wav" data-start="0" data-duration="{total:.2f}" data-volume="1"></audio>')
    if S.get('music'):
        m = S['music'] if os.path.isabs(S['music']) else os.path.join(base, S['music'])
        shutil.copy(m, os.path.join(out, 'assets', 'music' + os.path.splitext(m)[1]))
        els.append(f'<audio id="music" src="assets/music{os.path.splitext(m)[1]}" data-start="0" data-duration="{total:.2f}" '
                   f'data-volume="{S.get("music_volume", 0.35)}" data-fade-in="1" data-fade-out="2"></audio>')
    page = f'''<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>@font-face{{font-family:Readex;src:url(assets/fonts/ReadexPro-Medium.ttf);font-weight:500}}
@font-face{{font-family:Readex;src:url(assets/fonts/ReadexPro-Bold.ttf);font-weight:700}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;overflow:hidden;background:#000;font-family:Readex,sans-serif;color:#fff}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:#000}}
.clip{{position:absolute;inset:0}}
.scene{{position:absolute;inset:0;overflow:hidden;opacity:0}}
.scene video,.scene .still{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.still{{filter:contrast(1.06) saturate(1.12)}}
.glow{{position:absolute;inset:0;mix-blend-mode:screen}}
.ember{{position:absolute;top:1820px;border-radius:50%;background:#ffb347;box-shadow:0 0 12px 4px #ff7b1c}}
.dust{{position:absolute;border-radius:50%;background:#fff3d6;filter:blur(1px)}}
.rays{{position:absolute;inset:0;mix-blend-mode:screen;background:linear-gradient(115deg,rgba(255,230,170,0) 20%,rgba(255,230,170,.35) 35%,rgba(255,230,170,0) 45%,rgba(255,230,170,.25) 60%,rgba(255,230,170,0) 70%)}}
.rain{{position:absolute;inset:0;opacity:.35;background-image:repeating-linear-gradient(100deg,rgba(255,255,255,0) 0 18px,rgba(220,230,255,.5) 18px 19px);background-size:240px 240px}}
.scene::after{{content:"";position:absolute;inset:0;background:linear-gradient(to bottom,#0008 0%,#0000 22%,#0000 55%,#000b 100%)}}
.cap{{display:flex;align-items:flex-end;justify-content:center;padding:0 150px 720px 130px;z-index:5}}
.ctext{{font-size:66px;font-weight:700;line-height:1.35;text-align:center;text-shadow:0 4px 18px #000,0 0 4px #000}}
#title{{display:flex;align-items:flex-start;justify-content:center;padding-top:420px;z-index:6}}
.tbox{{text-align:center}}
.tt{{font-size:110px;font-weight:700;color:#f5c542;text-shadow:0 6px 30px #000}}
.ts{{font-size:44px;margin-top:10px;text-shadow:0 3px 14px #000}}
#badge{{z-index:7}}
#badge span{{position:absolute;top:300px;right:130px;background:#000a;border:2px solid #fff6;border-radius:30px;padding:6px 22px;font-size:30px}}
#end{{z-index:8;background:radial-gradient(ellipse at 50% 40%,#1d2a3a 0%,#05070b 75%);display:flex;align-items:center;justify-content:center}}
.ebox{{text-align:center}}
.et{{font-size:110px;font-weight:700;color:#f5c542}}
.es{{font-size:46px;margin-top:20px;color:#e8e8e8}}
</style><script src="assets/gsap.min.js"></script></head><body>
<div id="root" data-composition-id="root" data-width="1080" data-height="1920" data-fps="30" data-duration="{total:.2f}">
{chr(10).join(els)}
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
tl.set({{}}, {{}}, {total:.2f});
window.__timelines = window.__timelines || {{}};
window.__timelines["root"] = tl;
</script></div></body></html>'''
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(page)
    print('wrote', out, 'duration', round(total, 2))


if __name__ == '__main__':
    a = sys.argv[1:]; g = 'node_modules/gsap/dist/gsap.min.js'
    if '--gsap' in a:
        k = a.index('--gsap'); g = a[k + 1]; del a[k:k + 2]
    build(a[0], a[1], g)
