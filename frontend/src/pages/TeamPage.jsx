import { useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { usePatchStudio, useStudio, useTexts } from '../hooks/useApi'
import { AGENT_ICONS } from '../lib/icons'
import { copyText } from '../lib/copy'
import CodeBlock from '../components/CodeBlock'

export default function TeamPage() {
  const { data: studio } = useStudio()
  const { data: texts } = useTexts()
  const save = usePatchStudio()
  const qc = useQueryClient()
  const timer = useRef()

  const setRole = (i, r) => {
    const agents = studio.agents.map((a, j) => (j === i ? { ...a, r } : a))
    qc.setQueryData(['studio'], { ...studio, agents })
    clearTimeout(timer.current)
    timer.current = setTimeout(() => save.mutate({ agents }), 400)
  }

  return (
    <section className="px-[max(4vw,16px)] py-[clamp(20px,3vw,40px)]">
      <div className="mx-auto max-w-[1240px]">
        <h2 className="mb-2.5 text-2xl font-bold">الفريق: أربعة وكلاء</h2>
        <div className="mb-[26px] grid grid-cols-[repeat(auto-fit,minmax(min(100%,250px),1fr))] gap-3.5">
          {studio?.agents.map((a, i) => {
            const Icon = AGENT_ICONS[a.i] || AGENT_ICONS.bulb
            return (
              <div className="card" key={a.k}>
                <div className="mb-2.5 grid size-11 place-items-center rounded-xl bg-[color-mix(in_srgb,var(--ember)_14%,transparent)] text-ember">
                  <Icon className="size-[22px]" strokeWidth={1.8} />
                </div>
                <h3 className="text-lg font-bold">{a.n}</h3>
                <code className="block text-start text-[13px] text-mute" dir="ltr">.claude/agents/{a.k}.md</code>
                <label className="note mt-2.5 font-normal" htmlFor={`ag${i}`}>دوره</label>
                <textarea id={`ag${i}`} rows={4} className="min-h-24 text-[15px]" value={a.r} onChange={(e) => setRole(i, e.target.value)} />
                <button className="btn mt-2" onClick={() => copyText(texts?.agents[i] || '')}>انسخ ملف الوكيل</button>
              </div>
            )
          })}
        </div>
        <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,300px),1fr))] items-start gap-[22px]">
          <CodeBlock title="البرومت الكامل" ltrTitle={false} primary text={texts?.setup}>
            <p className="note mb-3">رسالة واحدة تلصقها في Claude Code بعد ربط حسابك بـGitHub، فيجهّز المستودع كله: الوكلاء وCLAUDE.md وأمر /produce.</p>
          </CodeBlock>
          <CodeBlock title=".claude/commands/produce.md" text={texts?.produce} file="produce.md" />
        </div>
      </div>
    </section>
  )
}
