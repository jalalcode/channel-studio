import { useState } from 'react'
import { Sparkles, Clapperboard, Crown, ChartBarBig, Cat, Landmark } from 'lucide-react'
import { STATIONS, STAGE_NAMES, STAGE_COLOR } from '../lib/stages'
import { useAiIdeas, useCreateVideo, useMeta } from '../hooks/useApi'
import { useUi } from '../store/ui'

export default function VideoList({ videos }) {
  const [title, setTitle] = useState('')
  const [kind, setKind] = useState('motion')
  const [genre, setGenre] = useState('history')
  const { selectedId, select, filter, setFilter } = useUi()
  const { data: meta } = useMeta()
  const create = useCreateVideo()
  const ideas = useAiIdeas()
  const shown = videos.filter((v) => filter < 0 || v.stage === filter)

  const submit = (e) => {
    e.preventDefault()
    const t = title.trim()
    if (!t) return
    create.mutate({ title: t, kind, genre }, { onSuccess: () => setTitle('') })
  }

  return (
    <div className="card">
      <div className="mb-2 flex gap-1.5" role="radiogroup" aria-label="نوع الفيديو">
        {[
          ['motion', 'موشن غرافيك', Clapperboard],
          ['drama', 'دراما تاريخية', Crown],
          ['race', 'سباق بيانات', ChartBarBig],
        ].map(([k, label, Icon]) => (
          <button
            key={k}
            type="button"
            role="radio"
            aria-checked={kind === k}
            onClick={() => setKind(k)}
            className={`btn min-h-9 flex-1 text-sm ${kind === k ? 'border-ember text-ember' : 'text-mute'}`}
          >
            <Icon className="size-4" /> {label}
          </button>
        ))}
      </div>
      {kind === 'drama' && (
        <div className="mb-2 flex gap-1.5" role="radiogroup" aria-label="أسلوب الدراما">
          {[
            ['history', 'تاريخي واقعي', Landmark],
            ['cartoon', 'كرتون حيوانات', Cat],
          ].map(([g, label, Icon]) => (
            <button
              key={g}
              type="button"
              role="radio"
              aria-checked={genre === g}
              onClick={() => setGenre(g)}
              className={`btn min-h-8 flex-1 text-[13px] ${genre === g ? 'border-amber text-amber' : 'text-mute'}`}
            >
              <Icon className="size-3.5" /> {label}
            </button>
          ))}
        </div>
      )}
      <form onSubmit={submit} className="flex flex-wrap gap-2">
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder={{ drama: genre === 'cartoon' ? 'فكرة الكرتون… مثلًا: قطة صغيرة تلعب تحت الشتا' : 'قصة تاريخية… مثلًا: يوم فتح الأندلس', race: 'موضوع البيانات… مثلًا: أكبر اقتصادات العالم' }[kind] || 'فكرة فيديو جديدة…'}
          aria-label="فكرة فيديو جديدة"
          autoComplete="off"
          className="flex-[1_1_180px]"
        />
        <button className="btn btn-pri" type="submit" disabled={create.isPending}>أضف فكرة</button>
      </form>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        {meta?.ai_enabled && (
          <button className="btn btn-ai" onClick={() => ideas.mutate()} disabled={ideas.isPending}>
            <Sparkles className="size-4" />
            {ideas.isPending ? 'المسوّق يفكّر…' : 'اقترح ٥ أفكار مع Claude'}
          </button>
        )}
        {filter >= 0 && (
          <button className="btn" onClick={() => setFilter(-1)}>اعرض الكل</button>
        )}
      </div>
      <ul className="mt-3.5 grid list-none gap-2 p-0">
        {shown.length === 0 && (
          <li className="px-1 py-[18px] text-mute">
            {filter < 0 ? 'لا توجد أفكار بعد. اكتب فكرة فوق أو اطلب من Claude اقتراحات.' : `لا يوجد فيديو في محطة «${STATIONS[filter]}».`}
          </li>
        )}
        {shown.map((v) => (
          <li key={v.id}>
            <button
              onClick={() => {
                select(v.id)
                if (window.innerWidth <= 820) document.getElementById('detail')?.scrollIntoView({ behavior: 'smooth' })
              }}
              aria-pressed={v.id === selectedId}
              className={`btn grid w-full justify-stretch gap-2 rounded-xl px-3.5 py-3 text-start font-normal ${
                v.id === selectedId ? 'border-ember shadow-[inset_-3px_0_0_var(--ember)]' : ''
              }`}
            >
              <span className="flex items-center gap-2 font-semibold">
                {v.kind === 'drama' && v.genre !== 'cartoon' && <Crown className="size-4 flex-none text-amber" aria-label="دراما" />}
                {v.kind === 'drama' && v.genre === 'cartoon' && <Cat className="size-4 flex-none text-amber" aria-label="كرتون" />}
                {v.kind === 'race' && <ChartBarBig className="size-4 flex-none text-teal" aria-label="سباق بيانات" />}
                {v.title}
              </span>
              <span className="grid grid-cols-6 gap-[3px]">
                {STATIONS.map((_, i) => (
                  <i key={i} className={`h-[5px] rounded-[3px] ${i < v.stage || v.stage === 6 ? 'bg-amber' : 'bg-line'}`} />
                ))}
              </span>
              <span className="flex justify-between gap-2 text-[13px] text-mute">
                <span className={`pill ${STAGE_COLOR[v.stage]}`}>
                  {v.job.status === 'running' ? 'يولّد…' : STAGE_NAMES[v.stage]}
                </span>
                {/* the date stays saved to prefill the form, but only a scheduled video shows it */}
                <span>{v.stage === 6 ? v.date : ''}</span>
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
