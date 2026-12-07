import { useMeta } from '../hooks/useApi'

export function useFormats() {
  const { data: meta } = useMeta()
  const list = meta?.formats || []
  return { list, byId: Object.fromEntries(list.map((f) => [f.id, f])) }
}

/** A small rectangle with the format's proportions. */
export function FormatShape({ format, size = 16 }) {
  if (!format) return null
  const r = format.width / format.height
  const w = r >= 1 ? size : Math.round(size * r)
  const h = r >= 1 ? Math.round(size / r) : size
  return (
    <span className="inline-grid place-items-center" style={{ width: size, height: size }} aria-hidden="true">
      <span className="rounded-[3px] border-2 border-current" style={{ width: w, height: h }} />
    </span>
  )
}

/** Video format chooser: vertical, portrait, square, landscape. */
export default function FormatPicker({ value, onChange, disabled, label = 'الصيغة' }) {
  const { list } = useFormats()
  if (!list.length) return null
  const current = list.find((f) => f.id === value)
  return (
    <div role="radiogroup" aria-label={label}>
      <span className="mb-1.5 block text-sm font-semibold">
        {label}
        {current && <span className="ms-2 font-normal text-mute">{current.desc}</span>}
      </span>
      <div className="flex flex-wrap gap-1.5">
        {list.map((f) => {
          const on = f.id === value
          return (
            <button
              key={f.id}
              type="button"
              role="radio"
              aria-checked={on}
              disabled={disabled}
              title={`${f.width}×${f.height} · ${f.desc}`}
              onClick={() => onChange(f.id)}
              className={`inline-flex min-h-9 items-center gap-1.5 rounded-full border px-3 text-sm font-semibold transition-colors disabled:opacity-45 ${
                on ? 'border-ember bg-[color-mix(in_srgb,var(--ember)_14%,transparent)]' : 'border-line'
              }`}
            >
              <span className={on ? 'text-ember' : 'text-mute'}>
                <FormatShape format={f} />
              </span>
              {f.name}
            </button>
          )
        })}
      </div>
    </div>
  )
}
