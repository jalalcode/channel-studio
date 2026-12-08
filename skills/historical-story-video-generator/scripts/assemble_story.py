#!/usr/bin/env python3
"""Join AI-generated story clips (e.g. from Gemini/Veo) into one vertical story video (HyperFrames).

    python3 assemble_story.py story.json outdir [--gsap node_modules/gsap/dist/gsap.min.js]

story.json:
  title, sub          title shown over the first scene, and its small line
  label               small badge on every scene (default "مشهد تمثيلي")
  xfade               crossfade between clips in seconds (default 0.6)
  music, music_volume optional music file under the clips' own sound
  scenes: [{clip, dur, start (trim in the file), text, hl: [words], volume}]
  end: {title, sub, dur}
"""
import json, os, shutil, sys, html

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', '..', 'explainer-video-generator', 'assets', 'fonts')


def build(spec_path, out, gsap):
    S = json.load(open(spec_path, encoding='utf-8'))
    base = os.path.dirname(os.path.abspath(spec_path))
    os.makedirs(os.path.join(out, 'assets', 'fonts'), exist_ok=True)
    for f in os.listdir(FONTS):
        shutil.copy(os.path.join(FONTS, f), os.path.join(out, 'assets', 'fonts', f))
    shutil.copy(gsap, os.path.join(out, 'assets', 'gsap.min.js'))
    xf = S.get('xfade', 0.6)
    els, js, t = [], [], 0.0
    for k, sc in enumerate(S['scenes']):
        src = sc['clip'] if os.path.isabs(sc['clip']) else os.path.join(base, sc['clip'])
        name = f'assets/clip{k}{os.path.splitext(src)[1]}'
        shutil.copy(src, os.path.join(out, name))
        d = sc['dur']
        vol = sc.get('volume', 1)
        els.append(f'<div class="scene" id="sc{k}">'
                   f'<video id="v{k}" src="{name}" data-start="{t:.2f}" data-duration="{d:.2f}" '
                   f'data-media-start="{sc.get("start", 0)}" data-volume="{vol}" data-fade-in="{xf}" data-fade-out="{xf}" '
                   f'data-has-audio="true" playsinline></video></div>')
        if k:
            js.append(f'tl.fromTo("#sc{k}",{{opacity:0}},{{opacity:1,duration:{xf},ease:"none"}},{t:.2f});')
        else:
            js.append('tl.set("#sc0",{opacity:1},0);')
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
    if S.get('music'):
        m = S['music'] if os.path.isabs(S['music']) else os.path.join(base, S['music'])
        shutil.copy(m, os.path.join(out, 'assets', 'music' + os.path.splitext(m)[1]))
        els.append(f'<audio src="assets/music{os.path.splitext(m)[1]}" data-start="0" data-duration="{total:.2f}" '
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
.scene video{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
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
