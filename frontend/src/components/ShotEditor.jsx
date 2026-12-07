import { useEffect, useMemo, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ChevronDown, ChevronUp, Plus, Save, Sparkles, Trash2, Undo2, Wand2 } from 'lucide-react'
import { api } from '../api/client'
import { useUi } from '../store/ui'
import ShotPreview from './ShotPreview'

const TYPE_NAMES = {
  title: 'عنوان كبير',
  icon: 'أيقونة',
  checklist: 'قائمة تُعلَّم',
  comment: 'تعليق يُكتب',
  window: 'نافذة برنامج',
  waveform: 'موجة صوت',
  notes: 'ملاحظات',
  stat: 'رقم يعدّ',
}
const BY_NAMES = { claude: 'صمّمها Claude', auto: 'تصميم تلقائي', manual: 'عدّلتها أنت' }
// what each type shows besides `text`
const FIELDS = {
  title: ['accent'],
  icon: ['icon'],
  checklist: ['items'],
  comment: ['label'],
  window: ['label', 'items'],
  waveform: [],
  notes: ['items'],
  stat: ['value'],
}
const TEXT_LABEL = {
  title: 'النص',
  icon: 'العنوان تحت الأيقونة',
  checklist: 'عنوان القائمة',
  comment: 'التعليق الذي يُكتب',
  window: 'النص في النافذة',
  waveform: 'النص تحت الموجة',
  notes: 'العنوان',
  stat: 'الوصف تحت الرقم',
}
const ITEMS_HINT = { checklist: '2 إلى 6 بنود', window: '1 إلى 4 أسطر', notes: '2 أو 3 ملاحظات' }
const BEAT_COLORS = ['#ff6a3d', '#2ee6b6', '#a78bfa', '#ffc21a', '#4fb3ff', '#ff7ab6', '#9be15d', '#f5a35c']

let nextKey = 1
const withKeys = (scenes) =>
  scenes.map((s) => ({ section: s.section, beats: s.beats.map((b) => ({ ...b, _k: nextKey++ })) }))
const strip = (scenes) => scenes.map((s) => ({ section: s.section, beats: s.beats.map(({ _k, ...b }) => b) }))

function Icon({ svg }) {
  return (
    <svg viewBox="0 0 24 24" className="size-5 fill-none stroke-current stroke-2" style={{ strokeLinecap: 'round', strokeLinejoin: 'round' }}>
      <g dangerouslySetInnerHTML={{ __html: svg || '' }} />
    </svg>
  )
}

function BeatFields({ beat, set, icons, iconSvgs }) {
  const [showIcons, setShowIcons] = useState(false)
  const fields = FIELDS[beat.type] || []
  return (
    <div className="grid gap-2.5">
      {beat.type === 'stat' && (
        <div>
          <label>الرقم</label>
          <input value={beat.value || ''} maxLength={8} onChange={(e) => set({ value: e.target.value })} placeholder="مثل ٣ أو 90%" />
        </div>
      )}
      <div>
        <label>{TEXT_LABEL[beat.type]}</label>
        <input value={beat.text || ''} maxLength={60} onChange={(e) => set({ text: e.target.value })} />
      </div>
      {fields.includes('accent') && (
        <div>
          <label>الكلمة الملوّنة (من النص)</label>
          <div className="flex flex-wrap gap-1.5">
            {(beat.text || '').split(/\s+/).filter(Boolean).map((w, i) => (
              <button
                key={`${w}-${i}`}
                type="button"
                className={`rounded-full border px-2.5 py-0.5 text-sm ${beat.accent === w ? 'border-ember bg-ember text-white' : 'border-line'}`}
                onClick={() => set({ accent: beat.accent === w ? '' : w })}
              >
                {w}
              </button>
            ))}
          </div>
        </div>
      )}
      {fields.includes('label') && (
        <div>
          <label>{beat.type === 'window' ? 'عنوان النافذة' : 'العنوان فوق الصندوق'}</label>
          <input value={beat.label || ''} maxLength={30} onChange={(e) => set({ label: e.target.value })} />
        </div>
      )}
      {fields.includes('items') && (
        <div>
          <label>البنود، سطر لكل بند ({ITEMS_HINT[beat.type]})</label>
          <textarea
            rows={3}
            value={(beat.items || []).join('\n')}
            onChange={(e) => set({ items: e.target.value.split('\n') })}
          />
        </div>
      )}
      {fields.includes('icon') && (
        <div>
          <label>الأيقونة</label>
          <button type="button" className="btn min-h-10 gap-2" onClick={() => setShowIcons((s) => !s)}>
            <Icon svg={iconSvgs[beat.icon]} /> {beat.icon || 'اختر'} {showIcons ? <ChevronUp className="size-4" /> : <ChevronDown className="size-4" />}
          </button>
          {showIcons && (
            <div className="mt-2 grid max-h-48 grid-cols-[repeat(auto-fill,minmax(40px,1fr))] gap-1 overflow-auto rounded-lg border border-line p-1.5">
              {icons.map((name) => (
                <button
                  key={name}
                  type="button"
                  title={name}
                  aria-label={name}
                  className={`grid aspect-square place-items-center rounded-md ${beat.icon === name ? 'bg-ember text-white' : 'hover:bg-line'}`}
                  onClick={() => {
                    set({ icon: name })
                    setShowIcons(false)
                  }}
                >
                  <Icon svg={iconSvgs[name]} />
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default function ShotEditor({ video: v }) {
  const qc = useQueryClient()
  const showToast = useUi((s) => s.showToast)
  const key = ['storyboard', v.id]
  const q = useQuery({
    queryKey: key,
    queryFn: () => api(`/api/videos/${v.id}/storyboard`).then((r) => r.data),
    staleTime: Infinity,
    retry: false,
  })
  const data = q.data
  const [draft, setDraft] = useState(null)
  const [dirty, setDirty] = useState(false)
  const [story, setStory] = useState(null)
  const [scene, setScene] = useState(0)
  const [active, setActive] = useState(null) // _k of the beat being edited
  const [seek, setSeek] = useState(null)
  const [busy, setBusy] = useState('')
  const timer = useRef(0)

  // server data -> editable draft
  useEffect(() => {
    if (!data) return
    setDraft(withKeys(data.scenes))
    setStory(data.story)
    setDirty(false)
    setScene((s) => Math.min(s, data.scenes.length - 1))
  }, [data])

  // live preview: unsaved edits are sanitized by the server, exactly as a save would be
  useEffect(() => {
    if (!dirty || !draft) return
    clearTimeout(timer.current)
    timer.current = setTimeout(() => {
      api(`/api/videos/${v.id}/storyboard/preview`, { method: 'POST', body: { scenes: strip(draft) } })
        .then((r) => setStory(r.data.story))
        .catch((e) => showToast(e.message))
    }, 300)
    return () => clearTimeout(timer.current)
  }, [draft, dirty, v.id, showToast])

  const range = useMemo(() => {
    const c = story?.captions?.[scene]
    return c ? [c.start, c.end] : [0, 1]
  }, [story, scene])

  if (q.isLoading) return <p className="note my-3">يجهّز تصميم اللقطات… (قد يأخذ لحظات إن كان Claude يصممها)</p>
  if (q.isError) return <p className="note my-3">تعذّر تحميل تصميم اللقطات: {q.error.message}</p>
  if (!draft || !story) return null

  const wide = (story.layout?.width || 1080) >= (story.layout?.height || 1920)
  const sc = data.scenes[scene]
  const words = sc.words
  const beats = draft[scene].beats
  const shown = new Set(story.shots.filter((s) => s.scene === scene).map((s) => s.beat))
  const capWords = story.captions[scene]?.words || []

  const edit = (fn) => {
    setDraft((d) => {
      const next = d.map((s, i) => (i === scene ? fn({ ...s, beats: s.beats.slice() }) : s))
      return next
    })
    setDirty(true)
  }
  const setBeat = (k, patch) =>
    edit((s) => ({ ...s, beats: s.beats.map((b) => (b._k === k ? { ...b, ...patch } : b)) }))
  const beatAt = (w) => {
    let idx = 0
    beats.forEach((b, i) => {
      if (b.word <= w) idx = i
    })
    return idx
  }
  const jumpTo = (wordIdx) => {
    const w = capWords[wordIdx]
    if (w) setSeek({ t: w.s })
  }

  const pickWord = (w) => {
    const b = beats.find((x) => x._k === active)
    const i = beats.indexOf(b)
    if (!b || i === 0) {
      jumpTo(w)
      return
    }
    if (beats.some((x) => x !== b && x.word === w)) {
      showToast('لقطة أخرى تبدأ عند هذه الكلمة')
      return
    }
    if (w === 0) {
      showToast('أول لقطة فقط تبدأ من أول كلمة')
      return
    }
    edit((s) => ({ ...s, beats: s.beats.map((x) => (x === b ? { ...x, word: w } : x)).sort((a, c) => a.word - c.word) }))
    jumpTo(w)
  }

  const addBeat = () => {
    const used = new Set(beats.map((b) => b.word))
    const last = beats[beats.length - 1]?.word ?? 0
    let w = Math.min(last + 3, words.length - 1)
    while (w > 0 && used.has(w)) w -= 1
    if (w <= 0 || used.has(w)) {
      showToast('لا مكان للقطة جديدة في هذا المشهد')
      return
    }
    const k = nextKey++
    edit((s) => ({
      ...s,
      beats: [...s.beats, { _k: k, word: w, type: 'title', text: words.slice(w, w + 4).join(' '), accent: '' }].sort((a, c) => a.word - c.word),
    }))
    setActive(k)
  }

  const removeBeat = (k) =>
    edit((s) => {
      const rest = s.beats.filter((b) => b._k !== k)
      if (rest[0]) rest[0] = { ...rest[0], word: 0 }
      return { ...s, beats: rest }
    })

  const changeType = (b, type) => {
    const patch = { type }
    if ((type === 'checklist' || type === 'notes' || type === 'window') && !(b.items || []).filter(Boolean).length) {
      patch.items = type === 'window' ? [b.text] : ['', '']
    }
    if (type === 'icon' && !b.icon) patch.icon = 'sparkles'
    if (type === 'comment' && !b.label) patch.label = 'التعليقات'
    if (type === 'window' && !b.label) patch.label = b.text
    setBeat(b._k, patch)
  }

  const save = async () => {
    setBusy('save')
    try {
      const r = await api(`/api/videos/${v.id}/storyboard`, { method: 'PUT', body: { scenes: strip(draft) } })
      qc.setQueryData(key, r.data)
      qc.invalidateQueries({ queryKey: ['videos'] })
      showToast(v.video_url ? 'حُفظ التصميم. أعد توليد الفيديو ليظهر فيه.' : r.message)
    } catch (e) {
      showToast(e.message)
    } finally {
      setBusy('')
    }
  }

  const regenerate = async () => {
    if ((data.by === 'manual' || dirty) && !window.confirm('إعادة التصميم تمسح تعديلاتك على اللقطات. تكمل؟')) return
    setBusy('regen')
    try {
      const r = await api(`/api/videos/${v.id}/storyboard/regenerate`, { method: 'POST' })
      qc.setQueryData(key, r.data)
      qc.invalidateQueries({ queryKey: ['videos'] })
      showToast(r.message)
    } catch (e) {
      showToast(e.message)
    } finally {
      setBusy('')
    }
  }

  const discard = () => {
    setDraft(withKeys(data.scenes))
    setStory(data.story)
    setDirty(false)
  }

  return (
    <div className="mt-4 border-t border-line pt-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="font-display text-lg font-bold">تصميم اللقطات</h4>
          <p className="note">
            {BY_NAMES[data.by] || data.by}
            {' · '}
            {data.timing === 'audio' ? 'التوقيت من الصوت الحقيقي' : 'توقيت تقديري (ولّد الصوت لتوقيت أدق)'}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {dirty && (
            <button className="btn min-h-10" onClick={discard} disabled={!!busy}>
              <Undo2 className="size-4" /> تراجع
            </button>
          )}
          <button className="btn btn-ai min-h-10" onClick={regenerate} disabled={!!busy}>
            <Wand2 className="size-4" /> {busy === 'regen' ? 'يعيد التصميم…' : 'أعد التصميم'}
          </button>
          <button className="btn btn-pri min-h-10" onClick={save} disabled={!dirty || !!busy}>
            <Save className="size-4" /> {busy === 'save' ? 'يحفظ…' : 'احفظ التصميم'}
          </button>
        </div>
      </div>

      <div className="mb-3 flex flex-wrap gap-1.5" role="tablist">
        {draft.map((s, i) => (
          <button
            key={i}
            role="tab"
            aria-selected={i === scene}
            className={`rounded-full border px-3 py-1 text-sm font-semibold ${i === scene ? 'border-ember bg-ember text-white' : 'border-line'}`}
            onClick={() => {
              setScene(i)
              setActive(null)
            }}
          >
            مشهد {i + 1}
          </button>
        ))}
      </div>

      <div className={`grid grid-cols-[minmax(0,1fr)] gap-4 ${wide ? '' : 'md:grid-cols-[minmax(0,1fr)_240px]'}`}>
        <div className={`order-2 min-w-0 ${wide ? "" : "md:order-1"}`}>
          <label htmlFor="sb-section">اسم القسم (الشارة أعلى الشاشة)</label>
          <input
            id="sb-section"
            maxLength={24}
            value={draft[scene].section}
            onChange={(e) => edit((s) => ({ ...s, section: e.target.value }))}
          />

          <p className="mt-3 mb-1.5 text-sm font-semibold">الكلام المنطوق</p>
          <p className="note mb-2">
            {active && beats.findIndex((b) => b._k === active) > 0
              ? 'اضغط الكلمة التي تبدأ عندها اللقطة المختارة.'
              : 'كل لون لقطة. اختر لقطة ثم اضغط كلمة لتغيير بدايتها.'}
          </p>
          <div className="mb-3 flex flex-wrap gap-1 rounded-xl border border-line p-2.5 leading-loose">
            {words.map((w, i) => {
              const bi = beatAt(i)
              const starts = beats[bi]?.word === i
              const color = BEAT_COLORS[bi % BEAT_COLORS.length]
              return (
                <button
                  key={i}
                  type="button"
                  onClick={() => pickWord(i)}
                  className="rounded-md px-1 text-base"
                  style={{
                    borderBottom: `3px solid ${color}`,
                    background: starts ? `color-mix(in srgb, ${color} 22%, transparent)` : 'transparent',
                    outline: beats[bi]?._k === active ? `1px dashed ${color}` : 'none',
                  }}
                >
                  {w}
                </button>
              )
            })}
          </div>

          <div className="grid grid-cols-[minmax(0,1fr)] gap-2.5">
            {beats.map((b, i) => {
              const open = b._k === active
              const color = BEAT_COLORS[i % BEAT_COLORS.length]
              return (
                <div key={b._k} className="rounded-xl border border-line" style={{ borderInlineStartWidth: 4, borderInlineStartColor: color }}>
                  <div className="flex items-center gap-2 p-2.5">
                    <button
                      type="button"
                      className="flex min-w-0 flex-1 items-center gap-2 text-start"
                      onClick={() => {
                        setActive(open ? null : b._k)
                        jumpTo(b.word)
                      }}
                      aria-expanded={open}
                    >
                      <span className="font-semibold whitespace-nowrap">لقطة {i + 1}</span>
                      <span className="pill flex-none text-mute">{TYPE_NAMES[b.type]}</span>
                      <span className="min-w-0 truncate text-sm text-mute">«{words[b.word]}» · {b.text}</span>
                    </button>
                    {!shown.has(i) && <span className="text-xs text-amber" title="تبدأ بعد السابقة بأقل من ثانية، فتُدمج معها">قصيرة جدًا</span>}
                    {beats.length > 1 && (
                      <button type="button" className="p-1 text-mute hover:text-ember" onClick={() => removeBeat(b._k)} aria-label={`احذف اللقطة ${i + 1}`}>
                        <Trash2 className="size-4" />
                      </button>
                    )}
                    {open ? <ChevronUp className="size-4 text-mute" /> : <ChevronDown className="size-4 text-mute" />}
                  </div>
                  {open && (
                    <div className="grid gap-2.5 border-t border-line p-2.5">
                      <div>
                        <label>نوع اللقطة</label>
                        <div className="flex flex-wrap gap-1.5">
                          {data.types.map((t) => (
                            <button
                              key={t}
                              type="button"
                              className={`rounded-full border px-2.5 py-0.5 text-sm ${b.type === t ? 'border-ember bg-ember text-white' : 'border-line'}`}
                              onClick={() => changeType(b, t)}
                            >
                              {TYPE_NAMES[t]}
                            </button>
                          ))}
                        </div>
                      </div>
                      <BeatFields beat={b} set={(p) => setBeat(b._k, p)} icons={data.icons} iconSvgs={story.icons} />
                      {i > 0 && <p className="note">تبدأ عند «{words[b.word]}». لتغييرها اضغط كلمة أخرى في الكلام المنطوق.</p>}
                    </div>
                  )}
                </div>
              )
            })}
            <button type="button" className="btn min-h-10 justify-self-start" onClick={addBeat} disabled={beats.length >= 8}>
              <Plus className="size-4" /> أضف لقطة
            </button>
          </div>
        </div>

        <div className={wide ? 'order-1 mx-auto w-full max-w-[560px]' : 'order-1 md:order-2'}>
          <div className={wide ? '' : 'md:sticky md:top-4'}>
            <ShotPreview story={story} range={range} seek={seek} />
            <p className="note mt-1 flex items-center gap-1">
              <Sparkles className="size-3.5" /> المعاينة بلا صوت، والفيديو النهائي بنفس الحركة.
            </p>
          </div>
        </div>
      </div>
      {v.video_url && dirty && <p className="note mt-3 text-amber">حفظ التصميم يلغي الفيديو المولّد، ثم تعيد توليده.</p>}
    </div>
  )
}
