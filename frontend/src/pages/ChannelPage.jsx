import { useRef, useState } from 'react'
import { usePatchStudio, useStudio, useTexts } from '../hooks/useApi'
import CodeBlock from '../components/CodeBlock'
import KindsEditor from '../components/KindsEditor'

const FIELDS = [
  ['name', 'اسم القناة'],
  ['niche', 'المجال'],
]
const SMALL = [
  ['dialect', 'اللهجة'],
  ['audience', 'الجمهور'],
  ['tone', 'النبرة'],
  ['len', 'طول الفيديو (ثانية)', 'number'],
]

export default function ChannelPage() {
  const { data: studio } = useStudio()
  if (!studio) return <div className="p-8 text-mute">يحمّل…</div>
  return <ChannelForm initial={studio.channel} />
}

function ChannelForm({ initial }) {
  const { data: texts } = useTexts()
  const save = usePatchStudio()
  const [form, setForm] = useState(initial)
  const timer = useRef()

  const set = (k, v) => {
    const next = { ...form, [k]: v }
    setForm(next)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => save.mutate({ channel: { [k]: k === 'len' ? Number(v) || 45 : v } }), 400)
  }
  const field = ([k, label, type]) => (
    <div className="mb-3.5" key={k}>
      <label htmlFor={`c-${k}`}>{label}</label>
      <input id={`c-${k}`} type={type || 'text'} min={type ? 10 : undefined} max={type ? 180 : undefined} value={form[k] ?? ''} onChange={(e) => set(k, e.target.value)} />
    </div>
  )

  return (
    <section className="px-[max(4vw,16px)] py-[clamp(20px,3vw,40px)]">
      <div className="mx-auto grid max-w-[1240px] grid-cols-[repeat(auto-fit,minmax(min(100%,300px),1fr))] items-start gap-[22px]">
        <div>
          <h2 className="mb-2.5 text-2xl font-bold">قواعد القناة</h2>
          <p className="note mb-4">ملف واحد يقرأه كل وكيل قبل أي عمل، فيمشي كل فيديو على نفس اللهجة والجمهور والممنوعات.</p>
          {FIELDS.map(field)}
          <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,200px),1fr))] gap-x-3">{SMALL.map(field)}</div>
          {field(['cta', 'جملة الختام'])}
          <div className="mb-3.5">
            <label htmlFor="c-forbid">الممنوعات (سطر لكل بند)</label>
            <textarea id="c-forbid" rows={4} value={form.forbid ?? ''} onChange={(e) => set('forbid', e.target.value)} />
          </div>
        </div>
        <CodeBlock title="CLAUDE.md" text={texts?.md} file="CLAUDE.md" />
      </div>
      <KindsEditor cta={form.cta || ''} />
    </section>
  )
}
