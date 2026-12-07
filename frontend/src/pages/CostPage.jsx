import { usePatchStudio, useStudio } from '../hooks/useApi'

const CLAUDE_PLANS = [{ n: 'Pro', p: 20 }, { n: 'Max 5x', p: 100 }, { n: 'Max 20x', p: 200 }]
const VOICE_PLANS = [{ n: 'مجاني / edge-tts', p: 0 }, { n: 'ElevenLabs Starter', p: 6 }, { n: 'ElevenLabs Creator', p: 22 }]

export default function CostPage() {
  const { data: studio } = useStudio()
  const save = usePatchStudio()
  if (!studio) return <div className="p-8 text-mute">يحمّل…</div>
  const c = studio.cost
  const cp = CLAUDE_PLANS[c.c]?.p ?? 0
  const vp = VOICE_PLANS[c.v]?.p ?? 0
  const total = cp + vp
  const rows = [
    [`Claude ${CLAUDE_PLANS[c.c]?.n}`, cp, 'var(--ember)'],
    ['الصوت', vp, 'var(--violet)'],
    ['النشر', 0, 'var(--teal)'],
  ]
  const setCost = (patch) => save.mutate({ cost: patch })

  return (
    <section className="px-[max(4vw,16px)] py-[clamp(20px,3vw,40px)]">
      <div className="mx-auto grid max-w-[1240px] grid-cols-[repeat(auto-fit,minmax(min(100%,300px),1fr))] items-start gap-[22px]">
        <div className="card">
          <h2 className="text-2xl font-bold">كم تكلّف القناة شهريًا؟</h2>
          <div className="mt-3.5 mb-1 font-display text-[clamp(44px,7vw,72px)] leading-none font-bold whitespace-nowrap tabular-nums">${total} / شهر</div>
          <p className="note m-0">≈ ${(total / c.n).toFixed(2)} للفيديو الواحد عند {c.n} فيديو</p>
          <div className="mt-[18px] grid gap-2.5">
            {rows.map(([label, val, color]) => (
              <div key={label} className="grid grid-cols-[7em_minmax(0,1fr)_4.5em] items-center gap-2.5 text-[15px]">
                <span>{label}</span>
                <span className="h-3.5 overflow-hidden rounded-[7px] bg-line">
                  <i className="block h-full rounded-[7px]" style={{ width: `${total ? (val / total) * 100 : 0}%`, background: color }} />
                </span>
                <span className="text-left tabular-nums">{val ? `$${val}` : 'مجانًا'}</span>
              </div>
            ))}
          </div>
          <div className="mt-5 grid grid-cols-[repeat(auto-fit,minmax(min(100%,200px),1fr))] gap-3">
            <div>
              <label htmlFor="p-claude">اشتراك Claude</label>
              <select id="p-claude" value={c.c} onChange={(e) => setCost({ c: +e.target.value })}>
                {CLAUDE_PLANS.map((p, i) => <option key={p.n} value={i}>{p.n} · ${p.p}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="p-voice">الصوت</label>
              <select id="p-voice" value={c.v} onChange={(e) => setCost({ v: +e.target.value })}>
                {VOICE_PLANS.map((p, i) => <option key={p.n} value={i}>{p.n} · ${p.p}</option>)}
              </select>
            </div>
          </div>
          <div className="mt-3.5">
            <label htmlFor="p-n">فيديوهات في الشهر: {c.n}</label>
            <input id="p-n" type="range" min={1} max={60} value={c.n} onChange={(e) => setCost({ n: +e.target.value })} className="border-0 p-0 accent-ember" />
          </div>
          <p className="note">الأسعار تقريبية، تأكّد من السعر الحالي قبل الاشتراك.</p>
        </div>
        <div className="card">
          <h2 className="text-2xl font-bold">النشر: اربط المنصات</h2>
          <p className="note">تُربط كموصلات (Connectors) في Claude.</p>
          <ul className="m-0 grid list-none gap-2 p-0">
            {Object.entries(studio.conn).map(([k, on]) => (
              <li key={k}>
                <label dir="ltr" className="m-0 flex min-h-[52px] items-center justify-between gap-2.5 rounded-xl border border-line px-3.5 py-2.5 font-mono text-base font-normal">
                  <span>{k}</span>
                  <span className="flex items-center gap-2">
                    <span className="note font-sans" dir="rtl">{on ? 'متصل' : 'غير متصل'}</span>
                    <input type="checkbox" className="size-[22px]" checked={on} aria-label={`${k} متصل`} onChange={(e) => save.mutate({ conn: { [k]: e.target.checked } })} />
                  </span>
                </label>
              </li>
            ))}
          </ul>
          <p className="note mt-3.5 border-s-[3px] border-ember ps-3">مفاتيح ElevenLabs وClaude تُحفظ في backend/.env فقط، ولا تُكتب في الواجهة ولا في المستودع.</p>
        </div>
      </div>
    </section>
  )
}
