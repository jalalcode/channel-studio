// Bar chart race: setup(story) builds the bars once, pose(t) places them at time t.
// Values move linearly between periods; ranks (bar positions) are smoothed by averaging the rank
// over the last RANK_WINDOW seconds, so overtakes slide instead of jumping. All from t: deterministic.
'use strict'

window.Race = (() => {
  const RANK_WINDOW = 0.3
  const RANK_SAMPLES = 9
  const AREA = { top: 470, bottom: 1500 }
  let S = null
  let rows = []
  let rtl = false
  let fmt = null

  const q = (sel) => document.querySelector(sel)
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v))
  const lerp = (a, b, p) => a + (b - a) * p
  const easeOut = (p) => 1 - Math.pow(1 - p, 3)
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])

  // a flag colour too dark (or too light) for the navy background is moved toward the middle
  function barColor(hex) {
    const n = parseInt(hex.slice(1), 16)
    let [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255]
    const l = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    if (l < 0.22) { const k = (0.32 - l) / (1 - l); [r, g, b] = [r, g, b].map((c) => Math.round(c + (255 - c) * k)) }
    if (l > 0.85) { [r, g, b] = [r, g, b].map((c) => Math.round(c * 0.8)) }
    return `rgb(${r},${g},${b})`
  }

  // progress through the periods (float index) at time t
  const periodAt = (t) => clamp((t - S.intro) / S.spp, 0, S.periods.length - 1)
  function valuesAt(p) {
    const i = Math.floor(p)
    const f = p - i
    return S.items.map((it) => lerp(it.values[i], it.values[Math.min(i + 1, it.values.length - 1)], f))
  }
  function ranksAt(t) {
    const v = valuesAt(periodAt(t))
    const order = v.map((x, i) => i).sort((a, b) => v[b] - v[a] || a - b)
    const rank = new Array(v.length)
    order.forEach((idx, r) => { rank[idx] = r })
    return { rank, v }
  }

  function setup(story) {
    S = story
    document.body.classList.add('race')
    rtl = S.items.some((it) => /[؀-ۿ]/.test(it.name))
    document.body.classList.toggle('race-rtl', rtl)
    fmt = new Intl.NumberFormat('en-US', { maximumFractionDigits: S.decimals, minimumFractionDigits: S.decimals })
    const root = q('#race')
    root.innerHTML = `
      <div class="r-title">${esc(S.title)}</div>
      <div class="r-sub">${esc(S.subtitle)}</div>
      <div class="r-chart"></div>
      <div class="r-counter"><svg viewBox="0 0 260 260"><circle class="r-ring-bg" cx="130" cy="130" r="112"/>
        <circle class="r-ring" cx="130" cy="130" r="112"/></svg><span class="r-period"></span></div>
      <div class="r-unit">${esc(S.unit)}</div>
      <div class="r-outro"></div>
      <div class="r-source">${S.source ? 'المصدر: ' + esc(S.source) : ''}</div>`
    const chart = root.querySelector('.r-chart')
    const h = (AREA.bottom - AREA.top) / S.bars
    rows = S.items.map((it) => {
      const row = document.createElement('div')
      row.className = 'r-row'
      row.style.height = `${h}px`
      row.style.setProperty('--h', `${h}px`)
      row.innerHTML = `<span class="r-name">${esc(it.name)}</span>
        <span class="r-track"><span class="r-bar" style="background:${barColor(it.color)}">
          ${it.flag ? `<img class="r-flag" src="${it.flag}" alt="">` : ''}</span>
        <span class="r-val"></span></span>`
      chart.appendChild(row)
      return { row, bar: row.querySelector('.r-bar'), val: row.querySelector('.r-val') }
    })
    const imgs = [...root.querySelectorAll('img')]
    return Promise.all(imgs.map((im) => im.decode().catch(() => null)))
  }

  function pose(t) {
    const h = (AREA.bottom - AREA.top) / S.bars
    // smoothed rank: the average rank over the last RANK_WINDOW seconds
    const sum = new Array(S.items.length).fill(0)
    let now = null
    for (let k = 0; k < RANK_SAMPLES; k++) {
      const r = ranksAt(t - (RANK_WINDOW * k) / (RANK_SAMPLES - 1))
      if (k === 0) now = r
      r.rank.forEach((x, i) => { sum[i] += x })
    }
    const v = now.v
    // the axis follows the leader, smoothed the same way
    let top = 0
    for (let k = 0; k < RANK_SAMPLES; k++) top += Math.max(...valuesAt(periodAt(t - (RANK_WINDOW * k) / (RANK_SAMPLES - 1))))
    top = Math.max(1e-9, top / RANK_SAMPLES)
    const intro = easeOut(clamp(t / 0.8))
    rows.forEach((r, i) => {
      const pos = sum[i] / RANK_SAMPLES
      const shown = v[i] > 0 && pos < S.bars + 0.5
      r.row.style.transform = `translateY(${pos * h}px)`
      r.row.style.opacity = shown ? clamp(S.bars - pos + 0.4) * intro : 0
      r.row.style.zIndex = String(1000 - Math.round(pos * 10))
      if (!shown) return
      r.bar.style.width = `${Math.max(0.6, (v[i] / top) * 100 * intro)}%`
      r.val.textContent = fmt.format(v[i])
    })
    const p = periodAt(t)
    const idx = Math.min(S.periods.length - 1, Math.round(p))
    q('.r-period').textContent = S.periods[idx]
    const frac = p >= S.periods.length - 1 ? 1 : p - Math.floor(p)
    const ring = q('.r-ring')
    const len = 2 * Math.PI * 112
    ring.style.strokeDasharray = `${len}`
    ring.style.strokeDashoffset = `${len * (1 - frac)}`
    // closing lines: the outro texts share the video, one after another
    const o = q('.r-outro')
    if (S.outro.length) {
      const k = Math.min(S.outro.length - 1, Math.floor((t / S.duration) * S.outro.length))
      if (o.dataset.k !== String(k)) { o.dataset.k = String(k); o.textContent = S.outro[k] }
      const local = t - (k * S.duration) / S.outro.length
      o.style.opacity = clamp(local / 0.4)
      o.style.transform = `translateY(${lerp(20, 0, easeOut(clamp(local / 0.4)))}px)`
    }
    q('.r-title').style.opacity = intro
    q('.r-title').style.transform = `translateY(${lerp(-30, 0, intro)}px)`
  }

  return { setup, pose }
})()
