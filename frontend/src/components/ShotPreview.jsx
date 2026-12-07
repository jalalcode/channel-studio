import { useEffect, useRef, useState } from 'react'
import { Pause, Play } from 'lucide-react'

/**
 * The real motion template (the one the render uses) in an iframe, posed by renderAt(t) in a loop.
 * story: the preview story from the API. range: [start, end) to loop. seek: {t} jumps there.
 */
export default function ShotPreview({ story, range, seek }) {
  const W = story?.layout?.width || 1080
  const H = story?.layout?.height || 1920
  const frame = useRef(null)
  const box = useRef(null)
  const [scale, setScale] = useState(0.25)
  const [ready, setReady] = useState(false)
  const [loaded, setLoaded] = useState(false)
  const [playing, setPlaying] = useState(true)
  const [t, setT] = useState(range[0])
  const tRef = useRef(range[0])

  // fit the 1080×1920 page into the box
  useEffect(() => {
    const el = box.current
    if (!el) return
    const ro = new ResizeObserver(() => setScale(el.clientWidth / W))
    ro.observe(el)
    return () => ro.disconnect()
  }, [W])

  // (re)build the scenes whenever the story changes
  useEffect(() => {
    const win = frame.current?.contentWindow
    if (!loaded || !story || !win?.setup) return
    let alive = true
    setReady(false)
    Promise.resolve(win.setup(structuredClone(story))).then(() => {
      if (!alive) return
      win.renderAt(tRef.current)
      setReady(true)
    })
    return () => {
      alive = false
    }
  }, [story, loaded])

  // a new range (another scene) starts from its beginning
  useEffect(() => {
    tRef.current = range[0]
    setT(range[0])
  }, [range[0], range[1]])

  useEffect(() => {
    if (seek) {
      tRef.current = seek.t
      setT(seek.t)
    }
  }, [seek])

  // play loop
  useEffect(() => {
    if (!ready) return
    const win = frame.current.contentWindow
    let raf = 0
    let last = performance.now()
    const tick = (now) => {
      const dt = Math.min(0.1, (now - last) / 1000)
      last = now
      if (playing) {
        let nt = tRef.current + dt
        if (nt >= range[1] || nt < range[0]) nt = range[0]
        tRef.current = nt
        setT(nt)
      }
      win.renderAt(Math.min(tRef.current, range[1] - 0.001))
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [ready, playing, range])

  const fmt = (s) => s.toFixed(1)

  return (
    <div className="flex flex-col gap-2">
      <div
        ref={box}
        dir="ltr"
        className="relative w-full overflow-hidden rounded-xl border border-line bg-black"
        style={{ aspectRatio: `${W} / ${H}` }}
      >
        <iframe
          ref={frame}
          title="معاينة اللقطات"
          src="/motion/template.html"
          onLoad={() => setLoaded(true)}
          className="absolute top-0 left-0 border-0"
          style={{ width: W, height: H, transform: `scale(${scale})`, transformOrigin: '0 0', pointerEvents: 'none' }}
        />
        {!ready && <div className="absolute inset-0 grid place-items-center text-sm text-white/70">يجهّز المعاينة…</div>}
      </div>
      <div className="flex items-center gap-2" dir="ltr">
        <button
          className="btn min-h-9 px-2.5"
          onClick={() => setPlaying((p) => !p)}
          aria-label={playing ? 'إيقاف مؤقت' : 'تشغيل'}
        >
          {playing ? <Pause className="size-4" /> : <Play className="size-4" />}
        </button>
        <input
          type="range"
          className="flex-1"
          min={range[0]}
          max={range[1]}
          step={0.01}
          value={Math.min(Math.max(t, range[0]), range[1])}
          onChange={(e) => {
            tRef.current = Number(e.target.value)
            setT(tRef.current)
          }}
          aria-label="الزمن"
        />
        <span className="w-20 text-end font-mono text-xs text-mute">
          {fmt(t - range[0])}/{fmt(range[1] - range[0])}ث
        </span>
      </div>
    </div>
  )
}
