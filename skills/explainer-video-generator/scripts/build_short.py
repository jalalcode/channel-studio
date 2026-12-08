#!/usr/bin/env python3
"""Build a vertical (9:16) explainer video as a HyperFrames composition.

    python3 build_short.py spec.json outdir [--gsap path/to/gsap.min.js]
    cd outdir && npx hyperframes lint && npx hyperframes render -o short.mp4

spec.json (paths are relative to the spec file):
{
  "brand": "...", "badge": "...", "accent": "#b0306a", "bg": "#fffaf6", "ink": "#3b2a2a",
  "lang": "ar", "dir": "rtl", "audio": "voice.wav"            (audio optional),
  "sections": [
    {"type": "hook", "dur": 6, "kicker": "...", "question": "...", "image": IMG, "stamp": "✗", "captions": [...]},
    {"type": "timeline", "dur": 10, "title": "...", "steps": [{"label": "...", "note": "..."}], "captions": [...]},
    {"type": "stats", "dur": 10, "title": "...", "stats": [{"value": "10", "label": "...", "pct": 100}], "image": IMG, "captions": [...]},
    {"type": "figure", "dur": 10, "name": "...", "role": "...", "before": IMG, "after": IMG,
     "before_label": "قبل", "after_label": "بعد", "note": "...", "captions": [...]},
    {"type": "conclusion", "dur": 8, "lines": ["..."], "cta": "...", "captions": [...]}
  ]
}
Optional: "logo_svg": "<path .../>" drawn on a 100x100 accent circle (default: first letter of brand); "hi": caption highlight colour.
Portrait images (h/w >= 1.3, ideally 1080x1920) fill the whole screen with pins in place; others are large cards ("fit": "full"|"card" forces either).
IMG = {"src": "img.png", "crop": {"x":0,"y":0,"w":300,"h":300,"iw":1100}, "label": "رسم توضيحي", "label_pos": "bl|br|tl|tr", "pins": [{"x":.5,"y":.3,"text":"..."}]}
Captions: list of strings (spread evenly over the section) or {"t": seconds-from-section-start, "text": "..."}.
"""
import html, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
E = html.escape
R = lambda x: round(float(x), 3)
W, H = 1080, 1920


class Build:
    def __init__(self, spec_path, out, gsap):
        self.spec = json.load(open(spec_path, encoding='utf-8'))
        self.base = os.path.dirname(os.path.abspath(spec_path))
        self.out, self.tw, self.n = out, [], 0
        for d in ('assets/img', 'assets/fonts'):
            os.makedirs(os.path.join(out, d), exist_ok=True)
        for f in os.listdir(os.path.join(HERE, '..', 'assets', 'fonts')):
            shutil.copy(os.path.join(HERE, '..', 'assets', 'fonts', f), os.path.join(out, 'assets/fonts', f))
        shutil.copy(gsap, os.path.join(out, 'assets/gsap.min.js'))

    def uid(self, p='e'):
        self.n += 1
        return f'{p}{self.n}'

    # ---------- helpers
    def asset(self, src):
        p = os.path.join(self.base, src); name = os.path.basename(p)
        shutil.copy(p, os.path.join(self.out, 'assets/img', name))
        return 'assets/img/' + name

    def img(self, v, box_w, box_h=None):
        """Image (optionally cropped) fitted to box_w (and box_h)."""
        src = self.asset(v['src']); i = self.uid('m')
        if v.get('crop'):
            c = v['crop']; s = box_w / c['w']
            if box_h: s = min(s, box_h / c['h'])
            inner = (f'<div class="crop" style="width:{R(c["w"]*s)}px;height:{R(c["h"]*s)}px">'
                     f'<img src="{src}" style="width:{R(c["iw"]*s)}px;left:{R(-c["x"]*s)}px;top:{R(-c["y"]*s)}px"></div>')
        else:
            mh = f';max-height:{box_h}px' if box_h else ''
            inner = f'<img class="full" src="{src}" style="max-width:{box_w}px{mh}">'
        pins = ''
        for k, p in enumerate(v.get('pins', [])):
            pins += (f'<div class="pin" id="{i}p{k}" style="right:{R((1 - p["x"]) * 100)}%;top:{p["y"]*100}%">'
                     f'<span class="dot"></span><span class="pl">{E(p["text"])}</span></div>')
        lab = f'<div class="ilabel {v.get("label_pos", "bl")}">{E(v["label"])}</div>' if v.get('label') else ''
        return i, f'<div class="frame" id="{i}"><div class="pinbox">{inner}{pins}</div>{lab}</div>', len(v.get('pins', []))

    def size(self, src):
        import struct
        with open(os.path.join(self.base, src), 'rb') as f:
            head = f.read(24)
        if head[:8] == b'\x89PNG\r\n\x1a\n':
            return struct.unpack('>II', head[16:24])
        return None

    def is_full(self, v):
        """Portrait drawings (h/w >= 1.3) fill the whole phone screen; others become large cards."""
        if v.get('crop') or v.get('fit') == 'card': return False
        if v.get('fit') == 'full': return True
        wh = self.size(v['src'])
        return bool(wh) and wh[1] / wh[0] >= 1.3

    def bg(self, v, a, b, fade_at=None):
        """Full-screen illustration (object-fit: cover, slow push-in), pins in screen pixels."""
        src = self.asset(v['src']); i = self.uid('bg'); self.last_bg = i
        w, h = self.size(v['src']); sc = max(W / w, H / h)
        iw, ih = w * sc, h * sc; ox, oy = (W - iw) / 2, (H - ih) / 2
        pins = ''
        for k, p in enumerate(v.get('pins', [])):
            x, y = ox + p['x'] * iw, oy + p['y'] * ih
            pins += (f'<div class="pin" id="{i}p{k}" style="right:{R(W - x)}px;top:{R(y)}px">'
                     f'<span class="dot"></span><span class="pl">{E(p["text"])}</span></div>')
            self.pop(f'#{i}p{k}', (fade_at or a) + 0.9 + k * 0.25, 0, 0.35, 0.3)
        lab = f'<div class="blabel">{E(v["label"])}</div>' if v.get('label') else ''
        html_ = (f'<div class="bgimg" id="{i}"><img src="{src}" id="{i}i" style="width:{R(iw)}px;height:{R(ih)}px;left:{R(ox)}px;top:{R(oy)}px">'
                 f'</div><div class="bgfx" id="{i}x">{pins}{lab}</div>')
        t0 = fade_at if fade_at is not None else a
        self.tw.append(f'tl.fromTo("#{i},#{i}x",{{opacity:0}},{{opacity:1,duration:0.6}},{R(t0)});')
        self.tw.append(f'tl.fromTo("#{i}i",{{scale:1.12}},{{scale:1,duration:{R(b - t0)},ease:"none"}},{R(t0)});')
        return html_

    def pop(self, sel, at, y=60, dur=0.55, scale=None):
        frm = f'opacity:0,y:{y}' + (f',scale:{scale}' if scale else '')
        to = 'opacity:1,y:0' + (',scale:1' if scale else '')
        self.tw.append(f'tl.fromTo("{sel}",{{{frm}}},{{{to},duration:{dur},ease:"back.out(1.6)"}},{R(at)});')

    def captions(self, sec, a, b):
        caps = sec.get('captions', [])
        if not caps: return ''
        items = []
        for k, c in enumerate(caps):
            if isinstance(c, str):
                t = a + 0.2 + k * (b - a - 0.2) / len(caps); items.append((t, c))
            else:
                items.append((a + c['t'], c['text']))
        out = []
        for k, (t, text) in enumerate(items):
            end = items[k + 1][0] if k + 1 < len(items) else b
            cid = self.uid('c'); words = text.split()
            spans = ' '.join(f'<span class="cw" id="{cid}w{j}">{E(w)}</span>' for j, w in enumerate(words))
            out.append(f'<div class="clip cap" id="{cid}" data-start="{R(t)}" data-duration="{R(end - t)}"><div class="cbox">{spans}</div></div>')
            self.tw.append(f'tl.fromTo("#{cid} .cbox",{{scale:0.85,opacity:0}},{{scale:1,opacity:1,duration:0.25,ease:"back.out(2)"}},{R(t)});')
            step = (end - t - 0.3) / max(1, len(words))
            for j in range(len(words)):
                self.tw.append(f'tl.set("#{cid}w{j}",{{color:"var(--hi)",scale:1.08}},{R(t + 0.1 + j*step)});')
                self.tw.append(f'tl.set("#{cid}w{j}",{{color:"#ffffff",scale:1}},{R(t + 0.1 + (j+1)*step)});')
        return ''.join(out)

    # ---------- sections
    def hook(self, s, a, b, sid):
        h = ''
        if s.get('kicker'):
            h += f'<div class="kicker" id="{sid}k">{E(s["kicker"])}</div>'; self.pop(f'#{sid}k', a + 0.1)
        q = s['question'].split()
        L = len(s['question']); fs = 112 if L <= 12 else 92 if L <= 18 else 76
        h += f'<h1 class="q" style="font-size:{fs}px">' + ' '.join(f'<span id="{sid}q{k}">{E(w)}</span>' for k, w in enumerate(q)) + '</h1>'
        for k in range(len(q)): self.pop(f'#{sid}q{k}', a + 0.3 + k * 0.18, 80, 0.5, 0.6)
        stamp = ''
        if s.get('stamp'):
            stamp = f'<div class="stamp" id="{sid}st">{E(s["stamp"])}</div>'
            self.tw.append(f'tl.fromTo("#{sid}st",{{opacity:0,scale:3,rotation:-30}},{{opacity:1,scale:1,rotation:-12,duration:0.35,ease:"power4.in"}},{R(a + 2.2)});')
        if s.get('image') and self.is_full(s['image']):
            return self.bg(s['image'], a, b) + h + f'<div class="stampfull">{stamp}</div>'
        if s.get('image'):
            i, im, _ = self.img(s['image'], 940, 700)
            h += f'<div class="stage">{im}{stamp}</div>'
            self.tw.append(f'tl.fromTo("#{i}",{{opacity:0,scale:1.25}},{{opacity:1,scale:1,duration:1.2,ease:"power2.out"}},{R(a + 0.2)});')
            self.tw.append(f'tl.to("#{i}",{{scale:1.06,duration:{R(b - a - 1.4)},ease:"none"}},{R(a + 1.4)});')
        return h

    def timeline(self, s, a, b, sid):
        h = f'<h2 id="{sid}t">{E(s["title"])}</h2>'; self.pop(f'#{sid}t', a + 0.1)
        steps = s['steps']; per = (b - a - 1.5) / len(steps)
        h += f'<div class="tl"><div class="rail"><div class="fill" id="{sid}f"></div></div>'
        for k, st in enumerate(steps):
            h += (f'<div class="step" id="{sid}s{k}"><div class="node">{k + 1}</div>'
                  f'<div class="sbody"><div class="sl">{E(st["label"])}</div>'
                  + (f'<div class="sn">{E(st["note"])}</div>' if st.get('note') else '') + '</div></div>')
            self.pop(f'#{sid}s{k}', a + 0.8 + k * per, 0, 0.5, 0.7)
            self.tw.append(f'tl.fromTo("#{sid}s{k} .node",{{scale:0}},{{scale:1,duration:0.4,ease:"back.out(3)"}},{R(a + 0.8 + k * per)});')
        h += '</div>'
        self.tw.append(f'tl.fromTo("#{sid}f",{{scaleY:0}},{{scaleY:1,duration:{R(b - a - 1.5)},ease:"none"}},{R(a + 0.8)});')
        return h

    def stats(self, s, a, b, sid):
        h = f'<h2 id="{sid}t">{E(s["title"])}</h2>'; self.pop(f'#{sid}t', a + 0.1)
        if s.get('image') and self.is_full(s['image']):
            h = self.bg(s['image'], a, b) + h
        elif s.get('image'):
            i, im, npins = self.img(s['image'], 940, 420)
            h += f'<div class="stage small">{im}</div>'
            self.tw.append(f'tl.fromTo("#{i}",{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.6}},{R(a + 0.3)});')
            for k in range(npins): self.pop(f'#{i}p{k}', a + 0.9 + k * 0.25, 0, 0.35, 0.3)
        h += '<div class="dials">'
        C = 2 * 3.14159 * 80
        for k, st in enumerate(s['stats']):
            t = a + 1.0 + k * 0.9 + (0.8 if s.get('image') else 0)
            h += (f'<div class="dial" id="{sid}d{k}"><svg viewBox="0 0 200 200"><circle class="bgc" cx="100" cy="100" r="80"/>'
                  f'<circle class="fgc" id="{sid}r{k}" cx="100" cy="100" r="80" stroke-dasharray="{R(C)}" stroke-dashoffset="{R(C)}"/></svg>'
                  f'<div class="dv" style="font-size:{[70, 70, 70, 56, 46][min(4, len(str(st["value"])))]}px">{E(str(st["value"]))}</div><div class="dl">{E(st["label"])}</div></div>')
            self.pop(f'#{sid}d{k}', t, 40, 0.5, 0.6)
            self.tw.append(f'tl.fromTo("#{sid}r{k}",{{strokeDashoffset:{R(C)}}},{{strokeDashoffset:{R(C * (1 - st.get("pct", 100) / 100))},duration:1.1,ease:"power2.out"}},{R(t + 0.2)});')
        return h + '</div>'

    def figure(self, s, a, b, sid):
        h = (f'<div class="who" id="{sid}w"><div class="name">{E(s["name"])}</div>'
             + (f'<div class="role">{E(s["role"])}</div>' if s.get('role') else '') + '</div>')
        self.pop(f'#{sid}w', a + 0.1)
        imgs = [s[k] for k in ('before', 'after') if s.get(k)]
        if imgs and all(self.is_full(v) for v in imgs):
            caps = s.get('captions', [])   # switch to "after" with the 2nd caption line
            mid = a + 0.2 + (b - a - 0.2) / len(caps) if len(caps) >= 2 and isinstance(caps[1], str) else a + (b - a) * 0.4
            layers = ''
            for k, key in enumerate(('before', 'after')):
                if not s.get(key): continue
                layers += self.bg(s[key], a, b, fade_at=(a if k == 0 else mid))
                if k == 0 and s.get('after'):
                    self.tw.append(f'tl.to("#{self.last_bg}x",{{opacity:0,duration:0.3}},{R(mid)});')
                lab = s.get(f'{key}_label', 'قبل' if key == 'before' else 'بعد')
                h += f'<div class="bigtag {key}" id="{sid}{key}">{E(lab)}</div>'
                self.pop(f'#{sid}{key}', (a + 0.6) if k == 0 else mid + 0.3, 60, 0.5, 0.7)
                if k == 0 and s.get('after'): self.tw.append(f'tl.to("#{sid}{key}",{{opacity:0,duration:0.3}},{R(mid)});')
            if s.get('note'):
                h += f'<div class="note" id="{sid}n">{E(s["note"])}</div>'; self.pop(f'#{sid}n', a + (b - a) * 0.72)
            return layers + h
        h += '<div class="ba">'
        for k, key in enumerate(('before', 'after')):
            if not s.get(key): continue
            i, im, _ = self.img(s[key], 300, 520)
            lab = s.get(f'{key}_label', 'قبل' if key == 'before' else 'بعد')
            h += f'<div class="bacell" id="{sid}{key}">{im}<div class="balab {key}">{E(lab)}</div></div>'
            self.pop(f'#{sid}{key}', a + 0.8 + k * (b - a) * 0.38, 80, 0.6, 0.85)
        h += '</div>'
        if s.get('note'):
            h += f'<div class="note" id="{sid}n">{E(s["note"])}</div>'; self.pop(f'#{sid}n', a + (b - a) * 0.7)
        return h

    def conclusion(self, s, a, b, sid):
        h = '<svg class="logo" id="%slg" viewBox="0 0 100 100"><use href="#logo"/></svg>' % sid
        self.tw.append(f'tl.fromTo("#{sid}lg",{{scale:0,rotation:-90}},{{scale:1,rotation:0,duration:0.8,ease:"back.out(1.8)"}},{R(a + 0.1)});')
        for k, l in enumerate(s.get('lines', [])):
            h += f'<div class="cl" id="{sid}l{k}">✓ {E(l)}</div>'; self.pop(f'#{sid}l{k}', a + 0.7 + k * 0.6)
        if s.get('cta'):
            h += f'<div class="cta" id="{sid}c">{E(s["cta"])}</div>'
            t = a + 0.9 + len(s.get('lines', [])) * 0.6
            self.pop(f'#{sid}c', t, 40, 0.5, 0.7)
            self.tw.append(f'tl.to("#{sid}c",{{scale:1.06,duration:0.5,yoyo:true,repeat:{max(1, int((b - t - 0.6) / 0.5) // 2 * 2 - 1)},ease:"sine.inOut"}},{R(t + 0.6)});')
        return h

    def run(self):
        sp = self.spec; t = 0.0; scenes = []; caps = []
        for k, s in enumerate(sp['sections']):
            a, b = t, t + s['dur']; sid = f's{k}'
            inner = getattr(self, s['type'])(s, a, b, sid)
            scenes.append(f'<div class="clip sec {s["type"]}" id="{sid}" data-start="{R(a)}" data-duration="{R(b - a)}">{inner}</div>')
            if k: self.tw.append(f'tl.fromTo("#{sid}",{{opacity:0,x:{-120 if sp.get("dir","rtl")=="rtl" else 120}}},{{opacity:1,x:0,duration:0.45,ease:"power3.out"}},{R(a)});')
            if k + 1 < len(sp['sections']): self.tw.append(f'tl.to("#{sid}",{{opacity:0,duration:0.3}},{R(b - 0.3)});')
            caps.append(self.captions(s, a, b))
            t = b
        D = R(t)
        audio = ''
        if sp.get('audio'):
            shutil.copy(os.path.join(self.base, sp['audio']), os.path.join(self.out, 'assets/voice.wav'))
            audio = f'<audio id="voice" src="assets/voice.wav" data-start="0" data-duration="{D}"></audio>'
        css = open(os.path.join(HERE, 'short.css'), encoding='utf-8').read()
        css = css.replace('#ffd1e1', sp.get('hi', '#ffd1e1')).replace('$ACCENT', sp.get('accent', '#b0306a')).replace('$BG', sp.get('bg', '#fffaf6')).replace('$INK', sp.get('ink', '#3b2a2a'))
        doc = f'''<!DOCTYPE html>
<html lang="{sp.get('lang', 'ar')}" dir="{sp.get('dir', 'rtl')}"><head><meta charset="utf-8">
<style>{css}</style><script src="assets/gsap.min.js"></script></head><body>
<div id="root" data-composition-id="root" data-width="{W}" data-height="{H}" data-fps="30" data-duration="{D}">
<div id="top" data-layout-ignore><div class="badge">{E(sp.get('badge', ''))}</div><div class="brand"><svg width="56" height="56" viewBox="0 0 100 100"><use href="#logo"/></svg>{E(sp.get('brand', ''))}</div></div>
{''.join(scenes)}
<div id="caps">{''.join(caps)}</div>
<div id="bar"><div id="barf"></div></div>
{audio}
<svg width="0" height="0" style="position:absolute"><defs><symbol id="logo" viewBox="0 0 100 100"><circle cx="50" cy="50" r="48" fill="{sp.get('accent', '#b0306a')}"/>
{sp.get('logo_svg') or f'<text x="50" y="66" font-size="46" font-weight="700" fill="#fff" text-anchor="middle" font-family="Readex">{E(sp.get("brand", "?")[:1])}</text>'}</symbol></defs></svg>
<script>
const tl = gsap.timeline({{ paused: true }});
tl.fromTo("#barf",{{scaleX:0}},{{scaleX:1,duration:{D},ease:"none"}},0);
{chr(10).join(self.tw)}
window.__timelines = window.__timelines || {{}};
window.__timelines["root"] = tl;
</script></div></body></html>
'''
        open(os.path.join(self.out, 'index.html'), 'w', encoding='utf-8').write(doc)
        print(f'{self.out}/index.html: {len(scenes)} sections, {len(self.tw)} tweens, {D}s, {W}x{H}')


if __name__ == '__main__':
    a = sys.argv[1:]; gsap = 'node_modules/gsap/dist/gsap.min.js'
    if '--gsap' in a:
        k = a.index('--gsap'); gsap = a[k + 1]; del a[k:k + 2]
    Build(a[0], a[1], gsap).run()
