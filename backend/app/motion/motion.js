// Motion template: setup(story) builds every scene once, renderAt(t) poses the frame at time t.
// Everything is computed from t (no CSS transitions, no clocks, no randomness), so a frame
// rendered twice is identical.
'use strict'

const ENTER = 0.35 // seconds of camera move into a shot
const EXIT = 0.2 // seconds of camera move out of a shot
const OVERLAP = 0.15 // the next shot starts coming in while the current one leaves
const SPEED = 1.8 // inner animations run this much faster than written, so a shot reads at once
const CHECK = '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
const SEND = '<svg viewBox="0 0 24 24"><path d="M3 20.5l18-8.5L3 3.5l2.5 8.5z"/></svg>'

let story = null
let built = [] // per scene: {el, parts}
const $ = (sel) => document.querySelector(sel)

// ---------- easing ----------
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v))
const prog = (t, start, dur) => clamp((t - start) / dur)
const easeOut = (p) => 1 - Math.pow(1 - p, 3)
const easeInOut = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2)
const back = (p) => { const c = 1.9; return 1 + (c + 1) * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2) }
const lerp = (a, b, p) => a + (b - a) * p
// a pop: 0 -> slight overshoot -> 1
const pop = (t, start, dur = 0.45) => back(prog(t, start, dur))
const hash = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x) }

function esc(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
}
function el(tag, cls, html) {
  const e = document.createElement(tag)
  if (cls) e.className = cls
  if (html !== undefined) e.innerHTML = html
  return e
}
function svgIcon(name) {
  return `<svg viewBox="0 0 24 24">${story.icons[name] || story.icons.sparkles || ''}</svg>`
}

// ---------- building ----------
const BUILD = {
  title(d, root) {
    const t = el('div', 'title')
    const words = d.text.split(/\s+/).filter(Boolean)
    const accent = new Set((d.accent || '').split(/\s+/).filter(Boolean))
    const ws = words.map((w) => {
      const s = el('span', 'tw' + (accent.has(w) ? ' accent' : ''), esc(w))
      t.appendChild(s)
      return s
    })
    const bar = el('div', 'bar')
    root.append(t, bar)
    return { ws, bar }
  },
  icon(d, root) {
    const tile = el('div', 'tile', svgIcon(d.icon))
    const label = el('div', 'tile-label', esc(d.text))
    root.append(tile, label)
    return { tile, label }
  },
  checklist(d, root) {
    const title = el('div', 'list-title', esc(d.text))
    const card = el('div', 'card')
    const rows = el('div', 'rows')
    const items = d.items.map((txt) => {
      const r = el('div', 'row', `<span class="box">${CHECK}</span><span class="txt">${esc(txt)}</span>`)
      rows.appendChild(r)
      return r
    })
    card.appendChild(rows)
    root.append(title, card)
    return { title, card, items }
  },
  comment(d, root) {
    const c = el('div', 'comment')
    c.innerHTML = `<div class="label">${esc(d.label)}</div>
      <div class="field"><div class="input"><span class="typed"></span><span class="caret"></span></div>
      <div class="send">${SEND}</div></div>`
    root.append(c)
    return { card: c, typed: c.querySelector('.typed'), caret: c.querySelector('.caret'), send: c.querySelector('.send'), chars: [...d.text] }
  },
  window(d, root) {
    const card = el('div', 'card')
    card.innerHTML = `<div class="card-head"><span>${esc(d.label)}</span><span class="dots"><i></i><i></i><i></i></span></div>`
    const rows = el('div', 'rows')
    const items = d.items.map((txt) => {
      const r = el('div', 'row', `<span class="box">${CHECK}</span><span class="txt">${esc(txt)}</span>`)
      rows.appendChild(r)
      return r
    })
    card.appendChild(rows)
    root.append(card)
    return { card, items }
  },
  waveform(d, root) {
    const wave = el('div', 'wave')
    const bars = []
    for (let i = 0; i < 34; i++) { const b = el('i'); wave.appendChild(b); bars.push(b) }
    const text = el('div', 'wave-text', esc(d.text))
    root.append(wave, text)
    return { wave, bars, text }
  },
  notes(d, root) {
    const box = el('div', 'notes')
    const items = d.items.map((txt) => { const n = el('div', 'note', esc(txt)); box.appendChild(n); return n })
    const title = el('div', 'list-title', esc(d.text))
    root.append(title, box)
    return { title, items }
  },
  stat(d, root) {
    const m = String(d.value).match(/^(\D*)([\d٠-٩.,]+)(.*)$/)
    const value = el('div', 'stat-value', esc(d.value))
    const text = el('div', 'stat-text', esc(d.text))
    root.append(value, text)
    let target = null
    if (m) {
      const digits = m[2].replace(/[٠-٩]/g, (c) => '٠١٢٣٤٥٦٧٨٩'.indexOf(c)).replace(/,/g, '')
      target = { pre: m[1], num: parseFloat(digits), post: m[3], dec: (digits.split('.')[1] || '').length, arabic: /[٠-٩]/.test(m[2]) }
    }
    return { value, text, target }
  },
}

// ---------- posing (lt = seconds since the scene started, d = scene length) ----------
const POSE = {
  title(p, lt, d) {
    p.ws.forEach((w, i) => {
      const s = pop(lt, 0.05 + i * 0.08, 0.4)
      w.style.transform = `translateY(${lerp(60, 0, clamp(s))}px) scale(${lerp(0.3, 1, s)})`
      w.style.opacity = clamp(s * 1.6)
    })
    const b = easeOut(prog(lt, 0.2 + p.ws.length * 0.08, 0.4))
    p.bar.style.transform = `scaleX(${b})`
  },
  icon(p, lt) {
    const s = pop(lt, 0.1, 0.6)
    const bob = Math.sin(lt * 2.2) * 10
    p.tile.style.transform = `translateY(${bob}px) rotateY(${lerp(80, 0, clamp(s))}deg) rotateZ(${lerp(-14, 0, clamp(s))}deg) scale(${lerp(0.2, 1, s)})`
    p.tile.style.opacity = clamp(s * 2)
    const l = pop(lt, 0.45, 0.5)
    p.label.style.transform = `translateY(${lerp(50, 0, clamp(l))}px) scale(${lerp(0.6, 1, l)})`
    p.label.style.opacity = clamp(l * 1.5)
  },
  checklist(p, lt, d) {
    const s = pop(lt, 0.05, 0.5)
    p.title.style.transform = `scale(${lerp(0.5, 1, s)})`
    p.title.style.opacity = clamp(s * 2)
    const c = easeOut(prog(lt, 0.2, 0.6))
    p.card.style.transform = `rotateX(${lerp(35, 6, c)}deg) translateY(${lerp(140, 0, c)}px)`
    p.card.style.opacity = c
    const n = p.items.length
    const span = Math.max(0.6, d - 1.3)
    p.items.forEach((r, i) => {
      const at = 0.7 + (span * i) / n
      const inP = easeOut(prog(lt, 0.35 + i * 0.08, 0.4))
      r.style.transform = `translateX(${lerp(-60, 0, inP)}px)`
      r.style.opacity = lerp(0, 1, inP) * (lt >= at ? 1 : 0.42)
      r.classList.toggle('done', lt >= at)
      const k = pop(lt, at, 0.35)
      r.querySelector('.box').style.transform = `scale(${lt >= at ? lerp(0.6, 1, k) : 1})`
    })
  },
  comment(p, lt, d) {
    const c = easeOut(prog(lt, 0.05, 0.6))
    p.card.style.transform = `rotateX(${lerp(-40, 0, c)}deg) translateY(${lerp(-120, 0, c)}px) scale(${lerp(0.8, 1, c)})`
    p.card.style.opacity = c
    const typeEnd = Math.max(1, d * 0.65)
    const n = Math.round(p.chars.length * prog(lt, 0.5, typeEnd - 0.5))
    p.typed.textContent = p.chars.slice(0, n).join('')
    p.caret.style.opacity = Math.floor(lt * 2.5) % 2 === 0 || n < p.chars.length ? 1 : 0
    const done = n >= p.chars.length
    p.send.style.background = done ? 'var(--accent)' : '#c9c1b8'
    p.send.style.transform = `scale(${done ? lerp(0.7, 1, pop(lt, typeEnd, 0.35)) : 1})`
  },
  window(p, lt, d) {
    const c = easeOut(prog(lt, 0.05, 0.7))
    const drift = Math.sin(lt * 0.9) * 2
    p.card.style.transform = `rotateY(${lerp(-38, -6 + drift, c)}deg) rotateX(${lerp(14, 4, c)}deg) scale(${lerp(0.75, 1, c)})`
    p.card.style.opacity = c
    const n = p.items.length
    const span = Math.max(0.6, d - 1.2)
    p.items.forEach((r, i) => {
      const at = 0.6 + (span * i) / n
      const k = easeOut(prog(lt, at, 0.4))
      r.style.opacity = k
      r.style.transform = `translateY(${lerp(30, 0, k)}px)`
      r.classList.toggle('done', lt >= at + 0.35)
    })
  },
  waveform(p, lt) {
    const s = easeOut(prog(lt, 0.05, 0.5))
    p.bars.forEach((b, i) => {
      const env = Math.sin((i / (p.bars.length - 1)) * Math.PI)
      const h = 30 + 250 * env * (0.35 + 0.65 * Math.abs(Math.sin(lt * 7 + i * 0.7) * Math.cos(lt * 3.1 + i * 1.3)))
      b.style.height = `${h * s}px`
      b.style.opacity = 0.35 + 0.65 * env
    })
    const k = pop(lt, 0.35, 0.5)
    p.text.style.transform = `translateY(${lerp(40, 0, clamp(k))}px) scale(${lerp(0.6, 1, k)})`
    p.text.style.opacity = clamp(k * 1.5)
  },
  notes(p, lt, d) {
    const s = pop(lt, 0.05, 0.5)
    p.title.style.transform = `scale(${lerp(0.5, 1, s)})`
    p.title.style.opacity = clamp(s * 2)
    const span = Math.max(0.6, d - 1)
    p.items.forEach((n, i) => {
      const k = pop(lt, 0.4 + (span * i) / p.items.length, 0.5)
      const tilt = (i % 2 ? 4 : -3.5) + (hash(i) - 0.5) * 2
      n.style.transform = `rotate(${tilt}deg) scale(${lerp(1.8, 1, clamp(k))}) translateZ(${lerp(300, 0, clamp(k))}px)`
      n.style.opacity = clamp(k * 2)
    })
  },
  stat(p, lt, d) {
    const s = pop(lt, 0.05, 0.55)
    p.value.style.transform = `scale(${lerp(0.3, 1, s)}) rotateX(${lerp(60, 0, clamp(s))}deg)`
    p.value.style.opacity = clamp(s * 2)
    if (p.target) {
      const k = easeOut(prog(lt, 0.1, Math.min(1.6, d * 0.6)))
      let v = (p.target.num * k).toFixed(p.target.dec)
      if (p.target.arabic) v = v.replace(/\d/g, (c) => '٠١٢٣٤٥٦٧٨٩'[c])
      p.value.textContent = `${p.target.pre}${v}${p.target.post}`
    }
    const k2 = pop(lt, 0.5, 0.5)
    p.text.style.transform = `translateY(${lerp(40, 0, clamp(k2))}px)`
    p.text.style.opacity = clamp(k2 * 1.5)
  },
}

// ---------- caption ----------
// Words are grouped into short phrases (at most MAX_WORDS words / MAX_CHARS letters, split at
// punctuation) shown one phrase at a time; the spoken word is coloured, upcoming ones dimmed.
const MAX_WORDS = 3
const MAX_CHARS = 17
const PUNCT = /[،,.؟?!:؛]$/
function groupWords(words) {
  const groups = []
  let cur = []
  let chars = 0
  words.forEach((w, i) => {
    const len = [...w.w].length
    if (cur.length && (cur.length >= MAX_WORDS || chars + len > MAX_CHARS)) { groups.push(cur); cur = []; chars = 0 }
    cur.push(i)
    chars += len + 1
    if (PUNCT.test(w.w)) { groups.push(cur); cur = []; chars = 0 }
  })
  if (cur.length) groups.push(cur)
  return groups
}
function poseCaption(t) {
  const cap = $('#caption')
  const caps = story.captions
  const found = caps.findIndex((s) => t >= s.start && t < s.end)
  const sc = found < 0 ? caps[caps.length - 1] : caps[found]
  const words = sc.words
  if (!words.length) { cap.style.opacity = 0; return }
  let i = words.findIndex((w) => t < w.e)
  if (i < 0) i = words.length - 1
  if (t < words[0].s) i = 0
  const g = sc.groups.findIndex((grp) => grp.includes(i))
  const grp = sc.groups[g]
  const key = `${caps.indexOf(sc)}:${g}`
  if (cap.dataset.key !== key) {
    cap.dataset.key = key
    cap.innerHTML = grp.map((k) => `<span class="w">${esc(words[k].w.replace(PUNCT, ''))}</span>`).join('')
  }
  const started = t >= words[0].s
  cap.querySelectorAll('.w').forEach((span, n) => {
    const k = grp[n]
    span.classList.toggle('on', k === i && started)
    span.classList.toggle('next', k > i || !started)
    const p = pop(t, words[k].s - 0.04, 0.28)
    const s = k === i && started ? lerp(0.8, 1.08, p) : (k < i ? 1 : 0.94)
    span.style.transform = `scale(${s}) translateY(${k === i && started ? lerp(18, 0, clamp(p)) : 0}px)`
  })
  const groupStart = words[grp[0]].s
  const k = pop(t, Math.max(sc.start, groupStart - 0.06), 0.3)
  cap.style.transform = `translateX(-50%) scale(${lerp(0.7, 1, k)})`
  cap.style.opacity = clamp(k * 2) * (1 - prog(t, sc.end - 0.1, 0.1))
}

// ---------- drama subtitle ----------
// The whole line, English above Arabic; the spoken Arabic word is lightly coloured.
function poseSubtitle(t) {
  const caps = story.captions
  let i = caps.findIndex((s) => t < s.end)
  if (i < 0) i = caps.length - 1
  const sc = caps[i]
  const box = $('#subtitle')
  if (box.dataset.key !== String(i)) {
    box.dataset.key = String(i)
    box.querySelector('.en').textContent = sc.line_en || ''
    const tokens = (sc.line || sc.words.map((w) => w.w).join(' ')).split(/\s+/).filter(Boolean)
    let spoken = 0
    box.querySelector('.ar').innerHTML = tokens
      .map((w) => (/[\p{L}\p{N}]/u.test(w) ? `<span data-k="${spoken++}">${esc(w)}</span>` : `<span>${esc(w)}</span>`))
      .join(' ')
  }
  const spans = box.querySelectorAll('.ar span[data-k]')
  const cur = sc.words.findIndex((w) => t >= w.s && t < w.e)
  spans.forEach((sp) => sp.classList.toggle('on', Number(sp.dataset.k) === cur))
  const first = sc.words.length ? sc.words[0].s : sc.start
  const k = easeOut(prog(t, Math.max(sc.start, first - 0.15), 0.25))
  box.style.opacity = k * (1 - prog(t, sc.end - 0.15, 0.15))
  box.style.transform = `translateX(-50%) translateY(${lerp(16, 0, k)}px)`
}

// ---------- ad ----------
// Each shot's headline pops in and settles; on the last shot the closing card rises in.
function poseAd(t) {
  const caps = story.captions
  let i = caps.findIndex((s) => t < s.end)
  if (i < 0) i = caps.length - 1
  const sc = caps[i]
  const title = $('#adtitle')
  const card = story.end_card || {}
  const ending = i === caps.length - 1 && Object.keys(card).length > 0
  document.body.classList.toggle('ending', ending)
  if (title.dataset.key !== String(i)) {
    title.dataset.key = String(i)
    title.textContent = ending ? '' : sc.text || ''
    title.dataset.text = title.textContent
  }
  const k = easeOut(prog(t, sc.start + 0.05, 0.4))
  title.style.opacity = clamp(k * 1.6) * (1 - prog(t, sc.end - 0.18, 0.18))
  title.style.transform = `translateY(${lerp(-40, 0, k)}px) scale(${lerp(1.25, 1, k)})`
  title.style.letterSpacing = `${lerp(14, 0, k)}px`
  const box = $('#endcard')
  if (!ending) { box.style.opacity = 0; return }
  const c = easeOut(prog(t, sc.start + 0.1, 0.55))
  box.style.opacity = clamp(c * 1.4)
  box.style.transform = `translateY(${lerp(120, 0, c)}px) scale(${lerp(0.92, 1, c)})`
  const price = box.querySelector('.price')
  const p = easeOut(prog(t, sc.start + 0.45, 0.4))
  price.style.transform = `scale(${lerp(0.4, 1, p) + Math.sin(prog(t, sc.start + 0.85, 0.5) * Math.PI) * 0.08})`
}

// ---------- before/after ----------
// The "before" picture covers the frame, then a divider slides across to show the "after" one:
// hold, sweep to a half-and-half split, hold, sweep the rest. Labels sit in each side's middle.
function poseReveal(t) {
  const caps = story.captions
  let i = caps.findIndex((s) => t < s.end)
  if (i < 0) i = caps.length - 1
  const sc = caps[i]
  const before = sc.bg && sc.bg.before
  const show = (v) => ['#reveal', '#rvline', '#rvlab-b', '#rvlab-a'].forEach((q) => ($(q).style.display = v ? 'block' : 'none'))
  if (!before) { show(false); return null }
  show(true)
  const layer = i % 2 ? $('#fb') : $('#fa') // the "after" picture, with its slow zoom
  const im = $('#rvimg')
  let pending = null
  if (im.dataset.src !== before) {
    im.dataset.src = before
    im.src = before
    pending = im.decode().catch(() => null)
  }
  im.style.transform = layer.style.transform
  const d = sc.end - sc.start
  const lt = t - sc.start
  let x = 1 // share of the width still showing "before" (from the left)
  if (lt > d * 0.28) x = lerp(1, 0.5, easeInOut(prog(lt, d * 0.28, d * 0.24)))
  if (lt > d * 0.68) x = lerp(0.5, 0, easeInOut(prog(lt, d * 0.68, d * 0.2)))
  const W = story.layout ? story.layout.width : 1080
  const fade = 1 - prog(t, sc.end - 0.15, 0.15)
  $('#reveal').style.clipPath = `inset(0 ${((1 - x) * 100).toFixed(2)}% 0 0)`
  $('#reveal').style.opacity = 1
  const line = $('#rvline')
  line.style.left = `${x * W}px`
  line.style.opacity = (x > 0.002 && x < 0.998 ? 1 : 0) * fade
  const lb = $('#rvlab-b')
  const la = $('#rvlab-a')
  lb.style.left = `${(x * W) / 2}px`
  la.style.left = `${((1 + x) * W) / 2}px`
  const intro = easeOut(prog(lt, 0.1, 0.35))
  lb.style.opacity = clamp((x - 0.12) * 5) * intro * fade
  la.style.opacity = clamp((0.88 - x) * 5) * fade
  return pending
}

// ---------- footage ----------
// Scene i shows on layer i % 2; the next scene fades in over the last XFADE seconds,
// and every clip slowly zooms (in on even scenes, out on odd ones) for a moving camera.
let XFADE = 0.35 // drama: 0.2, nearly a cut
const layers = () => [$('#fa'), $('#fb')]
function frameSrc(bg, lt) {
  if (bg.kind === 'image') return bg.src
  const n = Math.min(bg.count, Math.max(1, Math.floor(lt * bg.fps) + 1))
  return `${bg.dir}${String(n).padStart(5, '0')}.jpg`
}
function setLayer(img, bg, lt, d, i, opacity, z) {
  const src = frameSrc(bg, lt)
  const p = clamp(lt / Math.max(0.1, d))
  const zoom = i % 2 ? lerp(1.16, 1.04, p) : lerp(1.04, 1.16, p)
  const pan = (i % 3 - 1) * 24 * p
  img.style.transform = `scale(${zoom}) translateX(${pan}px)`
  img.style.opacity = opacity
  img.style.zIndex = z
  if (img.dataset.src !== src) {
    img.dataset.src = src
    img.src = src
    return img.decode().catch(() => null)
  }
  return null
}
function poseFootage(t) {
  const caps = story.captions
  let i = caps.findIndex((s) => t < s.end)
  if (i < 0) i = caps.length - 1
  const [a, b] = layers()
  const pending = []
  const cur = caps[i]
  const next = caps[i + 1]
  const used = new Set()
  if (cur.bg) {
    const img = i % 2 ? b : a
    pending.push(setLayer(img, cur.bg, t - cur.start, cur.end - cur.start, i, 1, 1))
    used.add(img)
  }
  if (next && next.bg && t > cur.end - XFADE) {
    const img = (i + 1) % 2 ? b : a
    const p = easeInOut(prog(t, cur.end - XFADE, XFADE))
    // a before/after shot comes in on its "before" picture, which the reveal then uncovers
    const nbg = next.bg.before ? { kind: 'image', src: next.bg.before } : next.bg
    pending.push(setLayer(img, nbg, 0, next.end - next.start, i + 1, p, 2))
    used.add(img)
  }
  for (const img of [a, b]) if (!used.has(img)) img.style.opacity = 0
  // the shade follows whether this moment has footage, so scenes without it keep the plain look
  const has = (s) => (s && s.bg ? 1 : 0)
  const shade = next && t > cur.end - XFADE ? lerp(has(cur), has(next), easeInOut(prog(t, cur.end - XFADE, XFADE))) : has(cur)
  $('#shade').style.opacity = shade
  $('#footage').style.opacity = 1
  return pending.filter(Boolean)
}

// ---------- chip ----------
function poseChip(t, idx) {
  const chip = $('#chip')
  const sc = story.shots[idx]
  if (!sc.section) { chip.style.opacity = 0; return }
  chip.querySelector('.num').textContent = sc.sectionNo
  chip.querySelector('.label').textContent = sc.section
  const k = pop(t, sc.sectionStart, 0.45)
  chip.style.transform = `translateX(-50%) translateY(${lerp(-60, 0, clamp(k))}px) scale(${lerp(0.6, 1, k)})`
  chip.style.opacity = clamp(k * 2)
}

// ---------- public ----------
window.setup = function (s) {
  story = s
  const root = document.documentElement.style
  root.setProperty('--accent', s.accent)
  // the template's mood: background tints and the paper colour of chips and captions
  const th = s.theme || {}
  ;['bg-1', 'bg-2', 'bg-3', 'paper'].forEach((k) => (th[k] ? root.setProperty('--' + k, th[k]) : root.removeProperty('--' + k)))
  // the format: frame size and where the chip, the shots and the caption sit
  const L = s.layout
  const px = { w: 'width', h: 'height', lw: 'lw', lh: 'lh', 'chip-top': 'chip', 'scene-top': 'scene', 'scene-h': 'scene_h', 'caption-top': 'caption' }
  Object.entries(px).forEach(([v, k]) => (L ? root.setProperty('--' + v, L[k] + 'px') : root.removeProperty('--' + v)))
  L ? root.setProperty('--ls', L.scale) : root.removeProperty('--ls')
  const css = `@font-face{font-family:"Readex";font-weight:700;src:url("${s.fonts.bold}")}
    @font-face{font-family:"Readex";font-weight:500;src:url("${s.fonts.medium}")}`
  // setup may run again (the editor's live preview): replace what the last call built
  document.getElementById('fonts-css')?.remove()
  const style = el('style', '', css)
  style.id = 'fonts-css'
  document.head.appendChild(style)
  const stage = $('#stage')
  stage.innerHTML = ''
  $('#caption').dataset.key = ''
  $('#subtitle').dataset.key = ''
  document.body.classList.remove('drama', 'cartoon', 'ad', 'beforeafter', 'ending', 'has-footage')
  XFADE = 0.35
  if (s.mode === 'race') {
    return document.fonts.ready.then(() => document.fonts.load('700 40px Readex')).then(() => window.Race.setup(s)).then(() => true)
  }
  if (s.mode === 'drama') {
    document.body.classList.add('drama', 'has-footage')
    if (s.genre === 'cartoon') document.body.classList.add('cartoon')
    if (s.genre === 'ad' || s.genre === 'beforeafter') {
      document.body.classList.add('ad')
      if (s.genre === 'beforeafter') document.body.classList.add('beforeafter')
      const card = s.end_card || {}
      ;['brand', 'price', 'cta'].forEach((k) => ($('#endcard .' + k).textContent = card[k] || ''))
    }
    XFADE = 0.2
    $('#watermark').textContent = s.watermark || ''
    return document.fonts.ready.then(() => document.fonts.load('700 40px Readex')).then(() => true)
  }
  s.captions.forEach((c) => { c.groups = groupWords(c.words) })
  if (s.captions.some((c) => c.bg)) document.body.classList.add('has-footage')
  // a section keeps its number and start time across consecutive scenes
  let no = 0
  let prev = null
  s.shots.forEach((sc, i) => {
    if (sc.section && sc.section !== prev) { no += 1; sc.sectionStart = sc.start }
    else if (sc.section) sc.sectionStart = s.shots[i - 1].sectionStart
    sc.sectionNo = new Intl.NumberFormat('ar-EG').format(no)
    prev = sc.section
  })
  built = s.shots.map((sc) => {
    const root = el('div', 'scene')
    stage.appendChild(root)
    const build = BUILD[sc.design.type] || BUILD.title
    return { root, parts: build(sc.design, root), type: BUILD[sc.design.type] ? sc.design.type : 'title' }
  })
  return document.fonts.ready.then(() => document.fonts.load('700 40px Readex')).then(() => true)
}

window.renderAt = function (t) {
  if (story.mode === 'race') {
    window.Race.pose(t)
    return true
  }
  if (story.mode === 'drama') {
    poseSubtitle(t)
    if (story.genre === 'ad' || story.genre === 'beforeafter') poseAd(t)
    const pending = poseFootage(t)
    if (story.genre === 'beforeafter') { const r = poseReveal(t); if (r) pending.push(r) }
    return pending.length ? Promise.all(pending).then(() => true) : true
  }
  const scenes = story.shots
  let idx = scenes.findIndex((s) => t < s.end)
  if (idx < 0) idx = scenes.length - 1
  // slow, continuous camera drift for depth
  $('#stage').style.transform = `rotateX(${Math.sin(t * 0.35) * 2.2}deg) rotateY(${Math.cos(t * 0.27) * 3}deg)`
  $('#glow').style.transform = `scale(${1 + Math.sin(t * 0.6) * 0.06})`

  built.forEach((b, i) => {
    const sc = scenes[i]
    const lt = t - sc.start
    const d = sc.end - sc.start
    const lead = i > 0 ? OVERLAP : 0
    const visible = t >= sc.start - lead - 0.001 && t < sc.end + 0.001
    b.root.style.visibility = visible ? 'visible' : 'hidden'
    if (!visible) return
    const inP = easeOut(prog(lt, -lead, ENTER))
    const outP = i < scenes.length - 1 ? easeInOut(prog(lt, d - EXIT, EXIT)) : 0
    const z = lerp(-500, 0, inP) + outP * 380
    const blur = (1 - inP) * 10 + outP * 12
    b.root.style.transform = `translateZ(${z}px) translateY(${lerp(80, 0, inP)}px) rotateX(${lerp(12, 0, inP)}deg)`
    b.root.style.opacity = inP * (1 - outP)
    b.root.style.filter = blur > 0.2 ? `blur(${blur.toFixed(1)}px)` : 'none'
    POSE[b.type](b.parts, Math.max(0, lt + lead * 0.5) * SPEED, d * SPEED)
  })
  poseChip(t, idx)
  poseCaption(t)
  const pending = poseFootage(t)
  // wait for new footage frames to decode, so the screenshot never catches an empty layer
  return pending.length ? Promise.all(pending).then(() => true) : true
}
