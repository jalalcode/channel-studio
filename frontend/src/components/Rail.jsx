import { STATIONS, STAGE_NAMES } from '../lib/stages'
import { STATION_ICONS } from '../lib/icons'
import { useUi } from '../store/ui'

export default function Rail({ videos, current }) {
  const { filter, setFilter, select } = useUi()
  const st = current ? current.stage : -1
  const counts = STATIONS.map((_, i) => videos.filter((v) => v.stage === i).length)
  const done = videos.filter((v) => v.stage === 6).length

  const onStation = (i) => {
    const f = filter === i ? -1 : i
    setFilter(f)
    const first = videos.find((v) => v.stage === f)
    if (f >= 0 && first) select(first.id)
  }

  return (
    <div className="bg-[radial-gradient(120%_140%_at_85%_0,#4a1d0c_0,#17110e_60%)] px-[max(4vw,16px)] py-[clamp(20px,3vw,40px)] text-[#f3ece6]">
      <div className="mx-auto max-w-[1240px]">
        <div className="mb-[22px] flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1.5">
          <span className="font-mono text-[22px] text-[#ffc21a]" dir="ltr">/produce</span>
          <p className="m-0 text-[#c9b8aa]">اضغط محطة لتصفية الفيديوهات عندها</p>
        </div>
        <div className="relative grid grid-cols-6">
          <i className="absolute start-[8.33%] end-[8.33%] top-[20px] h-[3px] rounded bg-[#3d2f25] sm:top-[27px]" />
          <i
            className="absolute start-[8.33%] top-[20px] h-[3px] rounded bg-[#ffc21a] transition-[width] duration-500 sm:top-[27px]"
            style={{ width: `${st < 0 ? 0 : (Math.min(st, 5) / 5) * 83.34}%` }}
          />
          {STATIONS.map((name, i) => {
            const Icon = STATION_ICONS[i]
            const lit = i <= st
            return (
              <button
                key={name}
                onClick={() => onStation(i)}
                aria-label={`${name}: ${counts[i]} فيديو`}
                className="relative grid cursor-pointer justify-items-center gap-1.5 border-0 bg-transparent px-0.5"
              >
                <span
                  className={`grid size-[42px] place-items-center rounded-full border-2 sm:size-14 ${
                    lit ? 'border-[#ffc21a] bg-[#ffc21a] text-[#1b1206]' : 'border-[#45362b] bg-[#241a14] text-[#9c8b7e]'
                  } ${i === st ? 'shadow-[0_0_0_6px_#ffc21a33]' : ''}`}
                >
                  <Icon className="size-[19px] sm:size-6" strokeWidth={1.8} />
                </span>
                <b
                  className={`font-display text-[13px] font-semibold sm:text-[15px] ${lit ? 'text-[#ffe7a3]' : 'text-[#9c8b7e]'} ${
                    filter === i ? 'underline underline-offset-[5px]' : ''
                  }`}
                >
                  {name}
                </b>
                <small className="text-[13px] text-[#b9a797]">{counts[i]}</small>
              </button>
            )
          })}
        </div>
        <div className="mt-[18px] text-sm text-[#c9b8aa]">
          {current ? (
            <>
              المحدد: <strong className="text-white">{current.title}</strong> · {STAGE_NAMES[current.stage]}
              {done ? ` · مجدول: ${done}` : ''}
            </>
          ) : (
            'لا يوجد فيديو محدد'
          )}
        </div>
      </div>
    </div>
  )
}
