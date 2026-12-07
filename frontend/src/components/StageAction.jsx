import { useState } from 'react'
import { Play, RefreshCw, Download, Clapperboard, Sparkles, LayoutTemplate } from 'lucide-react'
import { mediaUrl } from '../api/client'
import { useAiScript, useMeta, useStudio, useVideoAction } from '../hooks/useApi'
import { today } from '../lib/stages'
import { useFormats } from './FormatPicker'
import { copyText } from '../lib/copy'
import JobProgress from './JobProgress'
import ShotEditor from './ShotEditor'
import { useKinds } from './KindPicker'
import VideoPlayer from './VideoPlayer'

const CHECKS = ['الفكرة تعجب جمهوري فعلًا', 'الخطاف يمسك من أول ثانيتين', 'اللهجة والممنوعات مطبّقة']

function Box({ title, text, children }) {
  return (
    <div className="my-4 rounded-[14px] border-2 border-amber bg-[color-mix(in_srgb,var(--amber)_7%,transparent)] p-4">
      <h3 className="mb-1 text-xl font-bold">{title}</h3>
      {text && <p className="mb-3 text-mute">{text}</p>}
      {children}
    </div>
  )
}

export default function StageAction({ video: v }) {
  const act = useVideoAction()
  const write = useAiScript()
  const { data: meta } = useMeta()
  const { data: studio } = useStudio()
  const [date, setDate] = useState(v.date || today())
  const [shots, setShots] = useState(false)
  const kind = useKinds().byId[v.kind]
  const fmt = useFormats().byId[v.format]
  const platforms = fmt?.platforms || []
  const motion = meta?.video_style === 'motion'
  const ai = meta?.ai_enabled
  const running = v.job.status === 'running'
  const run = (action, extra) => act.mutate({ id: v.id, action, ...extra })
  const busy = act.isPending || running

  switch (v.stage) {
    case 0:
      return (
        <Box title="الفكرة جاهزة؟ خلّ الكاتب يشتغل" text={`وكيل الكاتب يكتب سكربت ${studio?.channel.len ?? 45} ثانية حسب CLAUDE.md${kind ? ` بهيكل «${kind.name}»: ${kind.desc}` : ''}.`}>
          <div className="flex flex-wrap gap-2">
            {ai && (
              <button className="btn btn-pri" disabled={write.isPending} onClick={() => write.mutate(v.id)}>
                <Sparkles className="size-4" /> {write.isPending ? 'الكاتب يكتب…' : 'اكتب السكربت مع Claude'}
              </button>
            )}
            <button className={`btn ${ai ? '' : 'btn-pri'}`} onClick={() => run('template', { toast: false })}>{kind ? `ابدأ من هيكل «${kind.name}»` : 'ابدأ من قالب'}</button>
          </div>
        </Box>
      )
    case 1:
      return (
        <Box title="راجع السكربت ثم أرسله للاعتماد" text="عدّل النص تحت كما تحب.">
          <div className="flex flex-wrap gap-2">
            <button className="btn btn-pri" disabled={!v.script.trim() || busy} onClick={() => run('advance')}>أرسل للاعتماد</button>
            {ai && (
              <button className="btn btn-ai" disabled={write.isPending} onClick={() => write.mutate(v.id)}>
                {write.isPending ? 'الكاتب يكتب…' : 'أعد الكتابة مع Claude'}
              </button>
            )}
          </div>
        </Box>
      )
    case 2:
      return (
        <Box title="الاعتماد عليك أنت" text="الشي الوحيد اللي ما يقدر Claude يسويه: يعرف وش يعجب جمهورك.">
          {CHECKS.map((t, i) => (
            <label key={t} className="my-1.5 flex min-h-9 items-center gap-2.5 text-base font-normal">
              <input
                type="checkbox"
                className="size-[22px] flex-none"
                checked={!!v.checks[i]}
                onChange={(e) => {
                  const checks = [...v.checks]
                  checks[i] = e.target.checked
                  act.mutate({ id: v.id, method: 'PATCH', body: { checks } })
                }}
              />
              {t}
            </label>
          ))}
          <div className="mt-2.5 flex flex-wrap gap-2">
            <button className="btn btn-pri" disabled={!v.checks.every(Boolean) || busy} onClick={() => run('advance')}>اعتمد</button>
            <button className="btn" onClick={() => run('back')}>رجّعه للكتابة</button>
          </div>
        </Box>
      )
    case 3:
      return (
        <Box title="الصوت" text="ولّد التعليق الصوتي واسمعه لتتأكد من الإيقاع قبل الرندر.">
          <div className="flex flex-wrap gap-2">
            <button className={`btn ${v.audio_url ? '' : 'btn-pri'}`} disabled={busy} onClick={() => run('voice')}>
              {v.audio_url ? <RefreshCw className="size-4" /> : <Play className="size-4" />}
              {v.audio_url ? 'أعد توليد الصوت' : 'ولّد الصوت'}
            </button>
            <button className={`btn ${v.audio_url ? 'btn-pri' : ''}`} disabled={!v.audio_url || busy} onClick={() => run('advance')}>
              الصوت جاهز، انتقل للرندر
            </button>
          </div>
          <JobProgress job={v.job} />
          {v.audio_url && !running && <audio key={v.audio_url} src={mediaUrl(v.audio_url)} controls className="mt-3 w-full" />}
        </Box>
      )
    case 4:
      return (
        <Box
          title={v.video_url ? 'شاهد الفيديو قبل الجدولة' : 'ولّد الفيديو'}
          text={
            v.video_url
              ? 'هذه النسخة النهائية. شاهدها كاملة، وإن أعجبتك وافق عليها لتنتقل للجدولة.'
              : `يُرندر فيديو ${fmt ? `${fmt.name} (${fmt.width}×${fmt.height})` : ''} من السكربت والصوت. الجدولة تُفتح بعد أن تشاهده وتوافق عليه.`
          }
        >
          {!running && <VideoPlayer video={v} />}
          <div className="flex flex-wrap gap-2">
            <button className={`btn ${v.video_url ? '' : 'btn-pri'}`} disabled={busy} onClick={() => run('render')}>
              {v.video_url ? <RefreshCw className="size-4" /> : <Clapperboard className="size-4" />}
              {v.video_url ? 'أعد توليد الفيديو' : 'ولّد الفيديو'}
            </button>
            {motion && (
              <button className={`btn ${shots ? 'border-ember' : ''}`} disabled={running} onClick={() => setShots((x) => !x)} aria-expanded={shots}>
                <LayoutTemplate className="size-4" /> {shots ? 'أخفِ تصميم اللقطات' : 'صمّم اللقطات'}
              </button>
            )}
            {v.video_url && !running && (
              <>
                <button className="btn btn-pri" disabled={busy} onClick={() => run('approve-video')}>شاهدته، وافق وانتقل للجدولة</button>
                <a className="btn no-underline" href={mediaUrl(v.video_url)} download={`${v.title}.mp4`}>
                  <Download className="size-4" /> نزّل
                </a>
              </>
            )}
          </div>
          <JobProgress job={v.job} />
          {motion && shots && !running && <ShotEditor video={v} />}
          <button
            className="btn mt-3 min-h-9 border-0 bg-transparent px-0 text-sm text-mute"
            onClick={() => copyText(`/produce ${v.title}\n\nالسكربت المعتمد:\n${v.script}\n\nالصوت جاهز، كمّل من مرحلة الرندر.`)}
          >
            أو انسخ أمر /produce لرندره في Claude Code
          </button>
        </Box>
      )
    case 5:
      return (
        <Box title="الجدولة" text="الفيديو الذي وافقت عليه. اختر اليوم والمنصات، والناشر يجدوله عبر Metricool.">
          <VideoPlayer video={v} compact />
          <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,220px),1fr))] gap-3">
            <div>
              <label htmlFor="d-date">تاريخ النشر</label>
              <input id="d-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
            </div>
            <div>
              {platforms.map((p) => (
                <label key={p} className="my-1.5 flex min-h-9 items-center gap-2.5 text-base font-normal">
                  <input
                    type="checkbox"
                    className="size-[22px] flex-none"
                    checked={v.plat.includes(p)}
                    onChange={(e) => {
                      const plat = e.target.checked ? [...new Set([...v.plat, p])] : v.plat.filter((x) => x !== p)
                      act.mutate({ id: v.id, method: 'PATCH', body: { plat } })
                    }}
                  />
                  {p}
                </label>
              ))}
            </div>
          </div>
          <div className="mt-2.5 flex flex-wrap gap-2">
            <button className="btn btn-pri" disabled={!v.plat.length || busy} onClick={() => run('schedule', { body: { date, plat: v.plat } })}>
              جدول الفيديو
            </button>
            <button className="btn" disabled={busy} onClick={() => run('render')}>أعد توليد الفيديو</button>
          </div>
        </Box>
      )
    default:
      return (
        <Box title="مجدول ✓" text={`${v.date} على ${v.plat.join('، ')}.`}>
          <VideoPlayer video={v} compact />
          <button className="btn" onClick={() => run('reopen')}>أعد فتحه للتعديل</button>
        </Box>
      )
  }
}
