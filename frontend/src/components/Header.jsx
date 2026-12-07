const TABS = [
  ['produce', 'الإنتاج'],
  ['channel', 'القناة · CLAUDE.md'],
  ['team', 'الفريق والبرومت'],
  ['cost', 'التكلفة والربط'],
]

export default function Header({ view }) {
  return (
    <header className="px-[max(4vw,16px)] pt-[clamp(20px,3vw,40px)]">
      <div className="mx-auto max-w-[1240px]">
        <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3.5">
          <div>
            <h1 className="text-[clamp(30px,4vw,44px)] font-bold tracking-tight">استوديو القناة</h1>
            <p className="mt-1.5 text-mute">أربعة وكلاء يكتبون ويصمّمون وينشرون، وأنت تعتمد الفكرة وتشاهد الفيديو قبل جدولته.</p>
          </div>
          <span className="text-[13px] text-mute">محفوظ في قاعدة البيانات</span>
        </div>
        <nav className="mt-[18px] flex flex-wrap gap-1 border-b border-line">
          {TABS.map(([id, label]) => (
            <a
              key={id}
              href={`#${id}`}
              aria-current={view === id ? 'page' : undefined}
              className={`-mb-px inline-flex min-h-11 items-center border-b-[3px] px-3.5 py-2.5 font-semibold no-underline ${
                view === id ? 'border-ember text-ink' : 'border-transparent text-mute'
              }`}
            >
              {label}
            </a>
          ))}
        </nav>
      </div>
    </header>
  )
}
