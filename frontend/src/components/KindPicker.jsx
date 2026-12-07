import { Clapperboard } from 'lucide-react'
import { useMeta } from '../hooks/useApi'

/** A Lucide icon from its SVG children (the server sends them, so custom templates can use any icon). */
export function SvgIcon({ svg, className = 'size-4' }) {
  if (!svg) return <Clapperboard className={className} aria-hidden="true" />
  return (
    <svg
      viewBox="0 0 24 24"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  )
}

export function KindIcon({ kind, className }) {
  return <SvgIcon svg={kind?.icon_svg} className={className} />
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
                <KindIcon kind={k} />
              </span>
              {k.name}
            </button>
          )
        })}
      </div>
    </div>
  )
}
