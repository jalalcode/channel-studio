import { Lightbulb, ListChecks, BookOpen, Scale, Newspaper, Quote, Clapperboard } from 'lucide-react'
import { useMeta } from '../hooks/useApi'

const ICONS = { lightbulb: Lightbulb, 'list-checks': ListChecks, 'book-open': BookOpen, scale: Scale, newspaper: Newspaper, quote: Quote }

export function KindIcon({ name, className = 'size-4' }) {
  const Icon = ICONS[name] || Clapperboard
  return <Icon className={className} aria-hidden="true" />
}

export function useKinds() {
  const { data: meta } = useMeta()
  const list = meta?.kinds || []
  return { list, byId: Object.fromEntries(list.map((k) => [k.id, k])) }
}

/** Video template chooser: one chip per kind, coloured like its video. */
export default function KindPicker({ value, onChange, disabled, label = 'نوع الفيديو', compact = false }) {
  const { list } = useKinds()
  if (!list.length) return null
  const current = list.find((k) => k.id === value)
  return (
    <div role="radiogroup" aria-label={label}>
      <span className="mb-1.5 block text-sm font-semibold">
        {label}
        {current && !compact && <span className="ms-2 font-normal text-mute">{current.desc}</span>}
      </span>
      <div className="flex flex-wrap gap-1.5">
        {list.map((k) => {
          const on = k.id === value
          return (
            <button
              key={k.id}
              type="button"
              role="radio"
              aria-checked={on}
              disabled={disabled}
              title={k.desc}
              onClick={() => onChange(k.id)}
              className="inline-flex min-h-9 items-center gap-1.5 rounded-full border px-3 text-sm font-semibold transition-colors disabled:opacity-45"
              style={
                on
                  ? { borderColor: k.accent, background: `color-mix(in srgb, ${k.accent} 18%, transparent)` }
                  : { borderColor: 'var(--line)' }
              }
            >
              <span style={{ color: k.accent }}>
                <KindIcon name={k.icon} />
              </span>
              {k.name}
            </button>
          )
        })}
      </div>
    </div>
  )
}
