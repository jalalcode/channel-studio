# دليل المطور: استوديو القناة

## نظرة عامة والقرارات المتخذة

تحويل التطبيق السابق (صفحة HTML واحدة تحفظ في localStorage) إلى:

| الجزء | التقنية |
|---|---|
| Backend | FastAPI + SQLModel + SQLite، مُدار بـ `uv` |
| Frontend | React 19 + Vite + Tailwind 4 + TanStack Query + Zustand + lucide-react + framer-motion |
| توليد الفيديو | Pillow (رسم المشاهد بالعربية عبر raqm) + ffmpeg (H.264/AAC، 1080×1920، 30fps) |
| الصوت | ElevenLabs إن وُجد المفتاح، وإلا edge-tts المجاني، وإلا صمت بنفس التوقيت |
| Claude | `anthropic` SDK، النموذج `claude-opus-5-5`، مع `fallbacks: "default"` عند الرفض |

افتراضات (لم تُحدَّد في الطلب): لغة واحدة (العربية، RTL)، ويب فقط، SQLite، بدون تسجيل دخول.

**القاعدة الجديدة الأساسية:** لا تُفتح الجدولة إلا بعد توليد الفيديو ومشاهدته والموافقة عليه.
القاعدة مفروضة في الـ backend (`app/services/videos.py`) وليس في الواجهة فقط:
- `advance` من مرحلة الرندر (4) مرفوض دائمًا (`watch_required`).
- `approve-video` يتطلب وجود `video_path`، ويضع `video_approved=True` وينقل إلى 5.
- `schedule` يتطلب المرحلة 5 و`video_approved`.
- تعديل السكربت يلغي الصوت والفيديو ويرجع الفيديو للمرحلة 3.

## خريطة العمل

```mermaid
flowchart LR
  UI[StageAction.jsx] --> H[hooks/useApi.js]
  H --> C[api/client.js]
  C --> R[api/videos.py]
  R --> S[services/videos.py]
  S --> J[services/jobs.py]
  J --> T[services/tts.py]
  J --> F[services/frames.py]
  J --> V[services/render.py → ffmpeg]
  S --> DB[(SQLite: video, setting)]
  J --> M[/media/videos/ID/video_HASH.mp4/]
```

مراحل الفيديو (`Video.stage`): 0 فكرة، 1 سكربت، 2 اعتماد، 3 صوت، 4 رندر/مشاهدة، 5 جدولة، 6 مجدول.

## تشغيل بيئة التطوير

```bash
cd backend
cp .env.example .env
uv sync
uv run uvicorn main:app --reload      # http://127.0.0.1:8000  (التوثيق: /docs)
uv run pytest                          # الاختبارات (تشمل رندر فيديو كامل بصوت صامت)
```

```bash
cd frontend
npm install
npm run dev                            # http://localhost:5173 ، /api و/media تُمرَّر إلى 8000
npm run build                          # dist/ ، يقدّمه الـ backend تلقائيًا على 8000
```

متغيرات `backend/.env`:

| المتغير | الدور |
|---|---|
| `ANTHROPIC_API_KEY` | يفعّل اقتراح الأفكار وكتابة السكربت. فارغ = الأزرار مخفية |
| `AI_ENABLED` | `true` لتفعيل Claude عند تسجيل الدخول بـ `ant auth login` بدل المفتاح |
| `CLAUDE_MODEL` | الافتراضي `claude-opus-5-5` |
| `TTS_PROVIDER` | `auto` / `elevenlabs` / `edge` / `silent` |
| `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` | صوت ElevenLabs |
| `EDGE_VOICE` | صوت edge-tts، الافتراضي `ar-SA-HamedNeural` |
| `DATABASE_URL`, `MEDIA_DIR`, `CORS_ORIGINS` | قاعدة البيانات ومجلد الملفات المولّدة وCORS |

## مرجع الدوال والخدمات

| الملف | الدالة/المكوّن | الدور | المدخلات | المخرجات |
|---|---|---|---|---|
| `app/core/responses.py` | `ok`, `fail`, `AppError` | صيغة الرد الموحدة | بيانات/رمز خطأ | `{success,data,error,message}` |
| `app/services/studio.py` | `seed`, `get_studio`, `patch_studio` | إعدادات القناة والوكلاء والتكلفة والربط | Session، تعديل جزئي | dict |
| `app/services/texts.py` | `claude_md`, `produce_md`, `setup_prompt`, `agent_file`, `template_script` | توليد النصوص | studio | نص |
| `app/services/script_parser.py` | `parse_script` | السكربت ← مشاهد | نص | `list[Scene]` |
| `app/services/tts.py` | `synthesize_scenes` | صوت لكل مشهد مع سلسلة بدائل | مشاهد، مجلد | مسارات mp3، المزوّد المستعمل |
| `app/services/frames.py` | `draw_scene` | رسم صورة 1080×1920 للمشهد | نص الشاشة والتعليق | PNG |
| `app/services/render.py` | `encode_segment`, `concat_segments` | ffmpeg: مقطع لكل مشهد (تقريب بطيء + fade) ثم الدمج | صور + صوت | MP4 |
| `app/services/jobs.py` | `start`, `_voice`, `_render` | مهام خلفية، تحدّث `job_*` على الفيديو | id | — |
| `app/services/videos.py` | `advance`, `approve_video`, `schedule`, ... | قواعد الانتقال بين المحطات | Video | Video |
| `app/services/ai.py` | `ideas`, `script` | المسوّق والكاتب عبر Claude | CLAUDE.md، عنوان | أفكار / سكربت |
| `frontend/src/hooks/useApi.js` | `useVideos`, `useVideoAction`, ... | TanStack Query، استطلاع كل ثانية أثناء التوليد | — | — |
| `frontend/src/components/StageAction.jsx` | `StageAction` | صندوق الإجراء لكل محطة، ومنه مشغّل الفيديو | video | JSX |

نقاط الـ API: `GET/PATCH /api/studio`، `GET /api/studio/texts`، `GET /api/studio/files/{CLAUDE.md|produce.md}`،
`GET/POST /api/videos`، `PATCH/DELETE /api/videos/{id}`، و`POST /api/videos/{id}/{template|advance|back|voice|render|approve-video|schedule|reopen|restore}`،
`POST /api/ai/ideas`، `POST /api/ai/videos/{id}/script`، `GET /api/meta`، `GET /api/health`.

## نقاط التدخل اليدوي

| ماذا | أين بالضبط | متى | مثال |
|---|---|---|---|
| مفتاح Claude | `backend/.env` → `ANTHROPIC_API_KEY` | لتفعيل أزرار Claude | `ANTHROPIC_API_KEY=sk-ant-...` |
| مفتاح ElevenLabs والصوت | `backend/.env` → `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` | لصوت أجود من edge-tts | — |
| تغيير قاعدة البيانات | `backend/.env` → `DATABASE_URL` | الإنتاج | `postgresql+psycopg://...` (أضف `uv add psycopg[binary]`) |
| CORS للإنتاج | `backend/.env` → `CORS_ORIGINS` | نشر الواجهة على نطاق آخر | `["https://studio.example.com"]` |
| عنوان الـ API للواجهة | `frontend/.env` → `VITE_API_URL` | الواجهة على نطاق آخر | `https://api.example.com` |
| شكل المشاهد (ألوان، خطوط، أحجام) | `backend/app/services/frames.py` (`ACCENTS`, `draw_scene`) | تخصيص هوية القناة | — |
| حركة الكاميرا وجودة الترميز | `backend/app/services/render.py` → `encode_segment` (`zoom`, `-crf`, `-preset`) | — | `-crf 18` لجودة أعلى |
| الخطوط | `backend/assets/fonts/ReadexPro-*.ttf` (OFL) | لتغيير خط الفيديو | ضع ttf بنفس الاسم |
| النشر الفعلي على المنصات | غير منفّذ: `schedule` يسجّل التاريخ والمنصات فقط | لربط Metricool أو API المنصات | أضف خدمة في `app/services/` وناديها من `videos.schedule` |
| المهام الخلفية | `app/services/jobs.py` تعمل داخل العملية نفسها؛ إعادة تشغيل الخادم توقفها (تُعلَّم كخطأ) | لحمل كبير | استعمل طابور مهام (RQ/Celery) |

## إضافة ميزة جديدة

1. **model**: حقل أو جدول في `app/models/`.
2. **schema**: نموذج الطلب في `app/schemas/`.
3. **service**: المنطق والقواعد في `app/services/` (ارمِ `AppError(code, رسالة_عربية)` عند الرفض).
4. **router**: نقطة في `app/api/` ترجع `ok(data, message)`، وسجّلها في `main.py` إن كانت ملفًا جديدًا.
5. **test**: في `backend/tests/`.
6. **hook**: في `frontend/src/hooks/useApi.js`.
7. **component/page**: في `frontend/src/components` أو `pages`.
