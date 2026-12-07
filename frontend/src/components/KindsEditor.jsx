import { useMemo, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowDown, ArrowUp, Copy, Download, Pencil, Plus, Trash2, Upload, X } from 'lucide-react'
import { api, kindsExportUrl } from '../api/client'
import { useUi } from '../store/ui'
import { SvgIcon, useKinds } from './KindPicker'

const BLANK = {
  name: '',
  desc: '',
  icon: 'sparkles',
  accent: '#E8744F',
  writer: '',
  designer: '',
  auto: { icons: true, stats: true },
  scenes: [
    { screen: '', said: '{title}… خلني أوريك', share: 10 },
    { screen: 'الفكرة', said: 'الفكرة الأساسية…', share: 40 },
    { screen: 'المثال', said: 'مثال سريع…', share: 40 },
    { screen: '', said: '{cta}', share: 10 },
  ],
}

/** Same arithmetic as kinds.starter_script on the server, for the live preview. */
function starter(kind, seconds, cta) {
  const total = kind.scenes.reduce((a, s) => a + (Number(s.share) || 0), 0) || 1
  const title = 'عنوان الفيديو'
  let t = 0
  return kind.scenes
    .filter((s) => s.said.trim())
    .map((s, i, arr) => {
      const start = Math.round(t)
      t += (seconds * (Number(s.share) || 0)) / total
      const end = i === arr.length - 1 ? seconds : Math.max(Math.round(t), start + 1)
      const text = s.said.replaceAll('{title}', title).replaceAll('{cta}', cta).replaceAll('{n}', '٣')
      const line = `مشهد ${i + 1} (${start}-${end}ث): ${text}`
      return s.said === '{cta}' ? line : `${line} | على الشاشة: ${s.screen || 'عنوان الفيديو'}`
    })
    .join('\n')
}

function KindForm({ initial, icons, seconds, cta, onSave, onCancel, saving }) {
  const [k, setK] = useState(initial)
  const [showIcons, setShowIcons] = useState(false)
  const set = (patch) => setK((x) => ({ ...x, ...patch }))
  const setScene = (i, patch) => set({ scenes: k.scenes.map((s, j) => (j === i ? { ...s, ...patch } : s)) })
  const move = (i, d) => {
    const sc = k.scenes.slice()
    ;[sc[i], sc[i + d]] = [sc[i + d], sc[i]]
    set({ scenes: sc })
  }
  const preview = useMemo(() => starter(k, seconds, cta), [k, seconds, cta])
  const total = k.scenes.reduce((a, s) => a + (Number(s.share) || 0), 0) || 1
  const valid = k.name.trim() && k.scenes.filter((s) => s.said.trim()).length >= 2

  return (
    <div className="card border-ember">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h3 className="text-xl font-bold">{initial.id ? 'تعديل القالب' : 'قالب جديد'}</h3>
        <button className="btn min-h-9 px-2.5" onClick={onCancel} aria-label="إغلاق">
          <X className="size-4" />
        </button>
      </div>

      <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
        <div>
          <label htmlFor="k-name">الاسم</label>
          <input id="k-name" maxLength={24} value={k.name} onChange={(e) => set({ name: e.target.value })} placeholder="مثل: وصفة" />
        </div>
        <div>
          <label htmlFor="k-desc">وصف قصير</label>
          <input id="k-desc" maxLength={60} value={k.desc} onChange={(e) => set({ desc: e.target.value })} placeholder="المكونات ثم الخطوات ثم النتيجة" />
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-end gap-4">
        <div>
          <label htmlFor="k-accent">اللون</label>
          <div className="flex items-center gap-2">
            <input
              id="k-accent"
              type="color"
              value={k.accent}
              onChange={(e) => set({ accent: e.target.value.toUpperCase() })}
              className="h-11 w-14 cursor-pointer p-1"
            />
            <span className="font-mono text-sm text-mute" dir="ltr">{k.accent}</span>
          </div>
        </div>
        <div>
          <span className="mb-1.5 block text-sm font-semibold">الأيقونة</span>
          <button type="button" className="btn min-h-11 gap-2" onClick={() => setShowIcons((x) => !x)} aria-expanded={showIcons}>
            <span style={{ color: k.accent }}>
              <SvgIcon svg={icons[k.icon]} className="size-5" />
            </span>
            {k.icon}
          </button>
        </div>
      </div>
      {showIcons && (
        <div className="mt-2 grid max-h-52 grid-cols-[repeat(auto-fill,minmax(42px,1fr))] gap-1 overflow-auto rounded-lg border border-line p-1.5">
          {Object.keys(icons).sort().map((name) => (
            <button
              key={name}
              type="button"
              title={name}
              aria-label={name}
              className={`grid aspect-square place-items-center rounded-md ${k.icon === name ? 'bg-ember text-white' : 'hover:bg-line'}`}
              onClick={() => {
                set({ icon: name })
                setShowIcons(false)
              }}
            >
              <SvgIcon svg={icons[name]} className="size-5" />
            </button>
          ))}
        </div>
      )}

      <h4 className="mt-5 mb-1 font-display text-lg font-bold">المشاهد</h4>
      <p className="note mb-2">
        ما يُقال في كل مشهد هو الهيكل الذي يبدأ منه السكربت. استعمل <code dir="ltr">{'{title}'}</code> للعنوان،
        و<code dir="ltr">{'{cta}'}</code> لجملة الختام، و<code dir="ltr">{'{n}'}</code> لعدد النقاط. «الحصة» نسبة المشهد من مدة الفيديو.
      </p>
      <div className="grid gap-2">
        {k.scenes.map((s, i) => (
          <div key={i} className="grid grid-cols-[minmax(0,1fr)] gap-2 rounded-xl border border-line p-2.5 sm:grid-cols-[110px_minmax(0,1fr)_90px_auto]">
            <input aria-label={`على الشاشة، مشهد ${i + 1}`} maxLength={24} value={s.screen} placeholder="على الشاشة" onChange={(e) => setScene(i, { screen: e.target.value })} />
            <input aria-label={`ما يُقال، مشهد ${i + 1}`} maxLength={140} value={s.said} placeholder="ما يُقال…" onChange={(e) => setScene(i, { said: e.target.value })} />
            <div className="flex items-center gap-1.5">
              <input
                aria-label={`الحصة، مشهد ${i + 1}`}
                type="number"
                min={1}
                max={100}
                value={s.share}
                onChange={(e) => setScene(i, { share: e.target.value })}
                className="!px-2 text-center"
              />
              <span className="text-xs whitespace-nowrap text-mute">{Math.round((seconds * (Number(s.share) || 0)) / total)}ث</span>
            </div>
            <div className="flex items-center gap-0.5">
              <button type="button" className="p-1.5 text-mute hover:text-ink disabled:opacity-30" disabled={i === 0} onClick={() => move(i, -1)} aria-label="انقل لأعلى">
                <ArrowUp className="size-4" />
              </button>
              <button type="button" className="p-1.5 text-mute hover:text-ink disabled:opacity-30" disabled={i === k.scenes.length - 1} onClick={() => move(i, 1)} aria-label="انقل لأسفل">
                <ArrowDown className="size-4" />
              </button>
              <button type="button" className="p-1.5 text-mute hover:text-ember disabled:opacity-30" disabled={k.scenes.length <= 2} onClick={() => set({ scenes: k.scenes.filter((_, j) => j !== i) })} aria-label={`احذف المشهد ${i + 1}`}>
                <Trash2 className="size-4" />
              </button>
            </div>
          </div>
        ))}
      </div>
      <button
        type="button"
        className="btn mt-2 min-h-10"
        disabled={k.scenes.length >= 10}
        onClick={() => set({ scenes: [...k.scenes.slice(0, -1), { screen: '', said: '', share: 15 }, ...k.scenes.slice(-1)] })}
      >
        <Plus className="size-4" /> أضف مشهدًا
      </button>

      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <div>
          <label htmlFor="k-writer">توجيه الكاتب (Claude)</label>
          <textarea id="k-writer" rows={4} maxLength={800} value={k.writer} onChange={(e) => set({ writer: e.target.value })} placeholder="مثل: اذكر المكونات بكمياتها، ثم الخطوات بالترتيب…" />
          <p className="note mt-1">إن تركته فارغًا يُطلب من الكاتب اتباع هيكل المشاهد.</p>
        </div>
        <div>
          <label htmlFor="k-designer">توجيه المصمم (Claude)</label>
          <textarea id="k-designer" rows={4} maxLength={600} value={k.designer} onChange={(e) => set({ designer: e.target.value })} placeholder="مثل: checklist للمكونات، وstat للوقت والحرارة…" />
          <p className="note mt-1">أنواع اللقطات: title، icon، checklist، comment، window، waveform، notes، stat.</p>
        </div>
      </div>
      <fieldset className="mt-3">
        <legend className="mb-1.5 text-sm font-semibold">التصميم التلقائي (بدون Claude)</legend>
        <label className="flex min-h-9 items-center gap-2.5 text-base font-normal">
          <input type="checkbox" className="size-[22px]" checked={k.auto.icons} onChange={(e) => set({ auto: { ...k.auto, icons: e.target.checked } })} />
          أيقونات للكلمات المعروفة (فيديو، صوت، مال…)
        </label>
        <label className="flex min-h-9 items-center gap-2.5 text-base font-normal">
          <input type="checkbox" className="size-[22px]" checked={k.auto.stats} onChange={(e) => set({ auto: { ...k.auto, stats: e.target.checked } })} />
          الأرقام تظهر كعدّاد كبير
        </label>
      </fieldset>

      <p className="mt-4 mb-1.5 text-sm font-semibold">هكذا يبدأ السكربت (فيديو {seconds} ثانية)</p>
      <pre className="md-block !max-h-60 whitespace-pre-wrap" dir="rtl" style={{ fontFamily: 'inherit' }}>{preview}</pre>

      <div className="mt-4 flex flex-wrap gap-2">
        <button className="btn btn-pri" disabled={!valid || saving} onClick={() => onSave(k)}>
          {saving ? 'يحفظ…' : 'احفظ القالب'}
        </button>
        <button className="btn" onClick={onCancel}>إلغاء</button>
        {!valid && <span className="note self-center">يحتاج اسمًا ومشهدين على الأقل.</span>}
      </div>
    </div>
  )
}

/** The channel's video templates: built-in ones (copy to start from) and the user's own (edit, delete). */
export default function KindsEditor({ cta }) {
  const qc = useQueryClient()
  const showToast = useUi((s) => s.showToast)
  const { list } = useKinds()
  const q = useQuery({ queryKey: ['kinds-edit'], queryFn: () => api('/api/studio/kinds').then((r) => r.data) })
  const icons = useQuery({ queryKey: ['icons'], queryFn: () => api('/api/studio/icons').then((r) => r.data), staleTime: Infinity })
  const [editing, setEditing] = useState(null)
  const [saving, setSaving] = useState(false)
  const fileRef = useRef(null)
  if (!q.data || !icons.data) return null
  const { custom, builtin, len } = q.data

  const persist = async (next, message) => {
    setSaving(true)
    try {
      await api('/api/studio', { method: 'PATCH', body: { kinds: next } })
      await Promise.all([qc.invalidateQueries({ queryKey: ['kinds-edit'] }), qc.invalidateQueries({ queryKey: ['meta'] })])
      qc.invalidateQueries({ queryKey: ['videos'] })
      setEditing(null)
      showToast(message)
    } catch (e) {
      showToast(e.message)
    } finally {
      setSaving(false)
    }
  }
  const save = (k) => {
    const next = k.id ? custom.map((c) => (c.id === k.id ? k : c)) : [...custom, k]
    persist(next, k.id ? `حُفظ القالب «${k.name}»` : `أُضيف القالب «${k.name}»`)
  }
  const remove = (c) => {
    if (!window.confirm(`حذف القالب «${c.name}»؟ الفيديوهات التي تستعمله ترجع لنوع «شرح».`)) return
    persist(custom.filter((x) => x.id !== c.id), `حُذف القالب «${c.name}»`)
  }
  const refresh = () =>
    Promise.all([qc.invalidateQueries({ queryKey: ['kinds-edit'] }), qc.invalidateQueries({ queryKey: ['meta'] })])
  const importFile = async (e) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    let payload
    try {
      payload = JSON.parse(await file.text())
    } catch {
      showToast('الملف ليس ملف قوالب (JSON) صالحًا')
      return
    }
    setSaving(true)
    try {
      const r = await api('/api/studio/kinds/import', { method: 'POST', body: payload })
      await refresh()
      showToast(r.message)
    } catch (err) {
      showToast(err.message)
    } finally {
      setSaving(false)
    }
  }
  const meta = Object.fromEntries(list.map((k) => [k.id, k]))

  return (
    <div className="mx-auto mt-8 max-w-[1240px]">
      <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
        <div>
          <h2 className="text-2xl font-bold">قوالب الفيديو</h2>
          <p className="note">كل قالب يحدد هيكل السكربت وتوجيه Claude وألوان الفيديو. انسخ قالبًا جاهزًا وعدّله، أو ابدأ من الصفر، أو استورد ملف قوالب.</p>
        </div>
        {!editing && (
          <div className="flex flex-wrap gap-2">
            <input ref={fileRef} type="file" accept=".json,application/json" className="hidden" onChange={importFile} aria-label="ملف القوالب" />
            <button className="btn" disabled={saving} onClick={() => fileRef.current?.click()}>
              <Upload className="size-4" /> استورد
            </button>
            {custom.length > 0 && (
              <a className="btn" href={kindsExportUrl()} download="قوالب الفيديو.json">
                <Download className="size-4" /> صدّر قوالبي
              </a>
            )}
            <button className="btn btn-pri" onClick={() => setEditing(structuredClone(BLANK))}>
              <Plus className="size-4" /> قالب جديد
            </button>
          </div>
        )}
      </div>

      {editing && (
        <div className="mb-4">
          <KindForm
            key={editing.id || 'new'}
            initial={editing}
            icons={icons.data}
            seconds={len}
            cta={cta}
            saving={saving}
            onSave={save}
            onCancel={() => setEditing(null)}
          />
        </div>
      )}

      <div className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,260px),1fr))] gap-2.5">
        {custom.map((c) => (
          <div key={c.id} className="card flex items-start gap-3 !p-3.5" style={{ borderColor: c.accent }}>
            <span className="mt-0.5" style={{ color: c.accent }}>
              <SvgIcon svg={icons.data[c.icon]} className="size-6" />
            </span>
            <div className="min-w-0 flex-1">
              <div className="font-semibold">{c.name}</div>
              <div className="note truncate">{c.desc || `${c.scenes.length} مشاهد`}</div>
            </div>
            <a className="p-1.5 text-mute hover:text-ink" href={kindsExportUrl([c.id])} download={`${c.name}.json`} aria-label={`صدّر ${c.name}`} title="صدّره كملف">
              <Download className="size-4" />
            </a>
            <button className="p-1.5 text-mute hover:text-ink" onClick={() => setEditing(structuredClone(c))} aria-label={`عدّل ${c.name}`}>
              <Pencil className="size-4" />
            </button>
            <button className="p-1.5 text-mute hover:text-ember" onClick={() => remove(c)} aria-label={`احذف ${c.name}`}>
              <Trash2 className="size-4" />
            </button>
          </div>
        ))}
        {Object.entries(builtin).map(([id, b]) => (
          <div key={id} className="card flex items-start gap-3 !p-3.5">
            <span className="mt-0.5" style={{ color: b.accent }}>
              <SvgIcon svg={meta[id]?.icon_svg} className="size-6" />
            </span>
            <div className="min-w-0 flex-1">
              <div className="font-semibold">
                {b.name} <span className="text-xs font-normal text-mute">· جاهز</span>
              </div>
              <div className="note truncate">{b.desc}</div>
            </div>
            <button
              className="p-1.5 text-mute hover:text-ink"
              onClick={() => setEditing({ ...structuredClone(b), name: `${b.name} (نسخة)` })}
              aria-label={`انسخ ${b.name} كقالب جديد`}
              title="انسخه وعدّله"
            >
              <Copy className="size-4" />
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}
