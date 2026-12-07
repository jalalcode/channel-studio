export default function JobProgress({ job }) {
  if (job.status === 'running') {
    const pct = Math.round(job.progress * 100)
    return (
      <div className="mt-3" aria-live="polite">
        <div className="mb-1 flex justify-between text-sm text-mute">
          <span>{job.message || 'جارٍ التوليد…'}</span>
          <span className="tabular-nums">{pct}٪</span>
        </div>
        <div className="h-2.5 overflow-hidden rounded-full bg-line">
          <div className="h-full rounded-full bg-amber transition-[width] duration-700" style={{ width: `${Math.max(pct, 3)}%` }} />
        </div>
      </div>
    )
  }
  if (job.status === 'error') return <p className="mt-3 border-s-[3px] border-ember ps-3 text-sm text-ember">{job.message}</p>
  if (job.message) return <p className="mt-3 border-s-[3px] border-amber ps-3 text-sm text-mute">{job.message}</p>
  return null
}
