import { useState } from 'react'
import { Trash2, Lock } from 'lucide-react'
import { useQueryClient } from '@tanstack/react-query'
import { useVideoAction } from '../hooks/useApi'
import { useDebouncedField } from '../hooks/useDebouncedField'
import { api } from '../api/client'
import { STAGE_COLOR, STAGE_NAMES } from '../lib/stages'
import { useUi } from '../store/ui'
import StageAction from './StageAction'
import KindPicker from './KindPicker'
import FormatPicker from './FormatPicker'

export default function VideoDetail({ video: v, videos }) {
  const act = useVideoAction()
  const qc = useQueryClient()
  const { select, showToast } = useUi()
  const patch = (body) => act.mutate({ id: v.id, method: 'PATCH', body })
  const [title, setTitle] = useDebouncedField(v.title, (t) => t.trim() && patch({ title: t }))
  const [script, setScript] = useDebouncedField(v.script, (s) => patch({ script: s }), 900)
  const [unlocked, setUnlocked] = useState(false)
  const hasMedia = !!(v.audio_url || v.video_url)
  const locked = v.stage >= 3 && !unlocked
  const running = v.job.status === 'running'

  const remove = () => {
    const i = videos.findIndex((x) => x.id === v.id)
    act.mutate(
      { id: v.id, method: 'DELETE', toast: false },
      {
        onSuccess: () => {
          const rest = videos.filter((x) => x.id !== v.id)
          select(rest[Math.min(i, rest.length - 1)]?.id ?? null)
          showToast(`حُذف «${v.title.slice(0, 30)}»`, async () => {
            await api(`/api/videos/${v.id}/restore`, { method: 'POST' })
            await qc.invalidateQueries({ queryKey: ['videos'] })
            select(v.id)
          })
        },
      },
    )
  }

  return (
    <div className="card" id="detail">
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <span className={`pill ${STAGE_COLOR[v.stage]}`}>{STAGE_NAMES[v.stage]}</span>
        <button className="btn" onClick={remove} disabled={running}>
          <Trash2 className="size-4" /> احذف
        </button>
      </div>
      <label htmlFor="d-title" className="mt-3">العنوان</label>
      <input
        id="d-title"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        className="rounded-none border-0 border-b bg-transparent px-0 py-1 font-display text-[22px] font-bold"
      />

      {v.mode === 'motion' && (
      <div className="mt-3">
        <KindPicker
          value={v.kind}
          disabled={running}
          onChange={(kind) => {
            if (kind === v.kind) return
            if (v.video_url && !window.confirm('تغيير النوع يغيّر ألوان الفيديو ولقطاته، فيُلغى الفيديو المولّد. تكمل؟')) return
            patch({ kind })
          }}
        />
        <div className="mt-3">
          <FormatPicker
            value={v.format}
            disabled={running}
            onChange={(format) => {
              if (format === v.format) return
              if (v.video_url && !window.confirm('تغيير الصيغة يغيّر مقاس الفيديو، فيُلغى الفيديو المولّد. تكمل؟')) return
              patch({ format })
            }}
          />
        </div>
      </div>
      )}

      <StageAction key={v.id} video={v} />

      <div className="flex flex-wrap items-center justify-between gap-2">
        <label htmlFor="d-script" className="mb-1.5">السكربت</label>
        {locked && (
          <button
            className="btn min-h-9 text-sm"
            disabled={running}
            onClick={() => {
              if (!hasMedia || window.confirm('تعديل السكربت يلغي الصوت والفيديو المولّدين ويرجع الفيديو لمرحلة الصوت. تكمل؟')) setUnlocked(true)
            }}
          >
            <Lock className="size-3.5" /> عدّل السكربت
          </button>
        )}
      </div>
      <textarea
        id="d-script"
        rows={9}
        readOnly={locked}
        value={script}
        onChange={(e) => setScript(e.target.value)}
        placeholder={v.mode === 'race' ? 'العنوان: …\nالبيانات:\nالاسم,2000,2001\nفرنسا,77,75' : v.mode === 'drama' ? 'لقطة 1 [قريبة] الملك: ماذا تفعلون؟ | EN: What are you doing? | صورة: … | حركة: …' : 'مشهد 1 (0-2ث): الخطاف… | على الشاشة: كلمة'}
        className={locked ? 'opacity-80' : ''}
        dir="auto"
      />
      {v.mode === 'race' ? (
        <div className="note mt-1 space-y-0.5">
          <p>أسطر الإعداد: «العنوان:»، «الوصف:»، «الوحدة:»، «المصدر:»، «الأعمدة: 12»، «الختام: جملة | جملة»، ثم «البيانات:» وتحته الجدول.</p>
          <p>الجدول: سطر العناوين «الاسم,2000,2001,…» ثم سطر لكل عنصر. يمكنك لصقه مباشرة من Google Sheets أو Excel. أسماء الدول تأخذ علمها ولونه تلقائيًا.</p>
          {v.race && !v.race.problems?.length && v.race.items > 0 && (
            <p className="text-teal">{v.race.items} عنصرًا ({v.race.flags} بعلم) · {v.race.periods} فترة من {v.race.first} إلى {v.race.last}</p>
          )}
          {v.race?.problems?.map((p) => (
            <p key={p} className="border-s-[3px] border-ember ps-2 text-ember">{p}</p>
          ))}
        </div>
      ) : v.mode === 'drama' ? (
        <div className="note mt-1 space-y-0.5">
          <p>اختياري: «النوع: كرتون» أو «النوع: إعلان» و«اللهجة: مغربية» (تختار أصوات اللهجة). للإعلان: «الراوي: امرأة»، و«العلامة:» و«السعر:» و«الطلب:» لبطاقة الختام، و«| نص: …» لعنوان كل لقطة. لقطة «قبل وبعد»: «| قبل: …» (الصورة قبل) و«صورة:» (نفس الكادر بعد). سطر «الأسلوب:» و«المكان:» بالإنجليزية، ثم سطر لكل شخصية: «الشخصية الاسم: وصف ثابت بالإنجليزية | صوت: رجل كبير / رجل شاب / امرأة / طفل».</p>
          <p>ثم سطر لكل لقطة: «لقطة N [واسعة/متوسطة/قريبة] المتكلم أو الراوي: الجملة | EN: الترجمة | صورة: ما يظهر | حركة: ما يتحرك | مع: من في الصورة».</p>
          {v.drama?.problems?.map((p) => (
            <p key={p} className="border-s-[3px] border-ember ps-2 text-ember">{p}</p>
          ))}
        </div>
      ) : (
        <p className="note mt-1">سطر لكل مشهد: «مشهد N (من-إلىث): النص المنطوق | على الشاشة: كلمة مفتاحية».</p>
      )}
    </div>
  )
}
