# دليل المطور: استوديو القناة

## نظرة عامة والقرارات المتخذة

تحويل التطبيق السابق (صفحة HTML واحدة تحفظ في localStorage) إلى:

| الجزء | التقنية |
|---|---|
| Backend | FastAPI + SQLModel + SQLite، مُدار بـ `uv` |
| Frontend | React 19 + Vite + Tailwind 4 + TanStack Query + Zustand + lucide-react + framer-motion |
| توليد الفيديو | **متحرك (الافتراضي):** قالب HTML/CSS/JS في `app/motion/` يُرسم إطارًا إطارًا في Chromium عبر Playwright ويُمرَّر إلى ffmpeg (H.264/AAC، 1080×1920، 30fps). **كلاسيكي (احتياطي):** Pillow + ffmpeg، صورة ثابتة لكل مشهد |
| الصوت | ElevenLabs إن وُجد المفتاح، وإلا edge-tts المجاني، وإلا صمت بنفس التوقيت |
| Claude | `anthropic` SDK، النموذج `claude-opus-5-5`، مع `fallbacks: "default"` عند الرفض |

افتراضات (لم تُحدَّد في الطلب): لغة واحدة (العربية، RTL)، ويب فقط، SQLite، بدون تسجيل دخول.

**القاعدة الجديدة الأساسية:** لا تُفتح الجدولة إلا بعد توليد الفيديو ومشاهدته والموافقة عليه.
القاعدة مفروضة في الـ backend (`app/services/videos.py`) وليس في الواجهة فقط:
- `advance` من مرحلة الرندر (4) مرفوض دائمًا (`watch_required`).
- `approve-video` يتطلب وجود `video_path`، ويضع `video_approved=True` وينقل إلى 5.
- `schedule` يتطلب المرحلة 5 و`video_approved`.
- تعديل السكربت يلغي الصوت والفيديو ويرجع الفيديو للمرحلة 3.

### الفيديو المتحرك (`VIDEO_STYLE=motion`)
1. **الصوت وتوقيت الكلمات** (`tts.py`): ElevenLabs عبر `/with-timestamps` (توقيت كل حرف ← كلمات)،
   وedge-tts عبر أحداث WordBoundary، وإلا توزيع تقديري حسب طول الكلمة. يُحفظ `audio/scene_XX.json` بجانب كل mp3.
2. **تصميم المشاهد** (`storyboard.py`): لكل مشهد قسم (`section`، شارة أعلى الشاشة) و«لقطات» (`beats`) تبدأ كل واحدة
   عند رقم كلمة منطوقة، فتتغير الصورة مع الكلام. الأنواع: `title`, `icon`, `checklist`, `comment`, `window`,
   `waveform`, `notes`, `stat`. يصممها Claude (مخرجات JSON بمخطط ثابت) إن كان مفعّلًا، وإلا تصميم تلقائي
   (عبارات الكلام كعناوين، الأرقام كـ stat، كلمات مفتاحية ← أيقونة). كل ما يرجع يُنقّى في `sanitize_scene`.
   يُحفظ في `media/videos/<id>/storyboard.json` ولا يُعاد طلب Claude إلا إذا تغيّر السكربت.
3. **القالب** (`app/motion/template.html`, `motion.css`, `motion.js`): `setup(story)` يبني اللقطات، و`renderAt(t)`
   يضع كل شيء حسب الزمن فقط (بلا انتقالات CSS ولا ساعة ولا عشوائية)، فالإطار نفسه يتكرر بنفس الشكل.
   المتصفح يشكّل العربية بنفسه. الأيقونات من Lucide (ISC) في `icons.json` (تُبنى بـ `node backend/scripts/build_icons.mjs`).
4. **الرسم** (`app/motion/render.py`): `build_story` يحوّل اللقطات إلى أزمنة مطلقة (ويدمج اللقطات الأقصر من `MIN_SHOT`)،
   و`render_frames` يقسّم الإطارات على عدة متصفحات بالتوازي (نصف الأنوية، حتى 4)، كل واحد يمرر لقطات JPEG
   إلى ffmpeg خاص به، ثم تُدمج الأجزاء مع الصوت. يعمل في عملية فرعية (`python -m app.motion.cli`)
   لأن Playwright لا يعمل داخل حلقة uvicorn على ويندوز. إن فشل المتصفح يرجع `jobs._render` للفيديو الكلاسيكي مع رسالة.
5. **محرر اللقطات** (`app/services/shots.py` + `frontend/src/components/ShotEditor.jsx`, `ShotPreview.jsx`): في مرحلة الرندر
   يعدّل المستخدم القسم ونوع كل لقطة ونصوصها وكلمة بدايتها. المعاينة الحية هي القالب نفسه (`/motion/template.html`
   في iframe، والخطوط من `/motion-fonts/`) يُستدعى فيه `setup` ثم `renderAt` في حلقة، فما يُرى هو ما سيُرسم.
   كل تعديل يمر على `POST …/storyboard/preview` (نفس `sanitize_scene`). الحفظ يكتب `by: "manual"` ببصمة السكربت
   وحده، فيبقى حتى يتغير السكربت، ويلغي الفيديو المولّد (والموافقة) ويرجع المرحلة 5 إلى 4.
   التوقيت من كلمات الصوت إن وُجد صوت حالي، وإلا تقدير (`WORD_SECONDS`).
6. **أنواع الفيديو** (`app/services/kinds.py`، عمود `video.kind`): كل نوع يعطي هيكل المشاهد (`starter_script`)،
   وتوجيهًا للكاتب (`ai.script`) والمسوّق (`ai.ideas`) والمصمم (`ai.storyboard`)، وخيارات التصميم التلقائي (`auto`)،
   وألوان القالب (`theme`: `accent`, `bg-1..3`, `paper` تصير متغيرات CSS في `setup`). النوع جزء من بصمة التصميم والفيديو.
   الأعمدة الجديدة تُضاف لقواعد البيانات القديمة في `db._add_missing_columns`.
   **القوالب الخاصة**: يصنعها المستخدم من صفحة القناة (`KindsEditor.jsx`) وتُحفظ في الإعداد `kinds` (جدول `Setting`)
   عبر `PATCH /api/studio`، بعد `kinds.sanitize_custom` (اسم، ٢–١٠ مشاهد بحصص ١–١٠٠، لون hex، أيقونة من `icons.json`،
   معرّف `c_…`). `all_kinds()` يدمجها مع المدمجة، و`theme_from_accent` يشتق الخلفية والورق من اللون.
   `GET /api/studio/kinds` يعطي القوالب الخاصة والمدمجة بالشكل القابل للتعديل (للنسخ)، و`GET /api/studio/icons` الأيقونات.
   القالب المحذوف يرجع فيديوهاته إلى `explainer` (`kinds.valid`).
   التصدير: `GET /api/studio/kinds/export?ids=…` يعطي `{"type": "channel-studio/video-templates", "version": 1, "kinds": [...]}`
   بلا المعرّفات (`kinds.export_file`). الاسم يضعه زر الواجهة (`download="…"`)، لأن المتصفحات تُسقط `filename*` غير اللاتيني.
   الاستيراد: `POST /api/studio/kinds/import` يقبل الملف أو قائمة أو قالبًا واحدًا (`kinds.merge_import`): معرّفات جديدة دائمًا،
   ورقم للاسم المكرر، وما زاد على `MAX_CUSTOM` يُتخطّى.
7. **الصيغ** (`app/services/formats.py`، عمود `video.format`): لكل صيغة مقاس الإطار، والمنصات المناسبة، وتخطيط القالب
   المتحرك (`motion`: لوحة تخطيط تُصغَّر بـ `scale` داخل الإطار، ومواضع الشارة واللقطات والترجمة بالبكسل)،
   وتخطيط الفيديو الكلاسيكي (`classic`: نسب من الارتفاع). `formats.layout` يصل إلى القالب داخل `story.layout`
   فيضبط متغيرات CSS (`--w`, `--h`, `--lw`, `--lh`, `--ls`, `--chip-top`…)، والمتصفح يفتح بمقاس الصيغة.
8. **اللقطات الحقيقية** (`app/services/broll.py`، عند وجود `PEXELS_API_KEY`): لكل مشهد عبارة بحث إنجليزية `broll`
   (يكتبها Claude في الـ storyboard، وإلا `storyboard.guess_broll` من كلمات مفتاحية). يُبحث عن فيديو عمودي في Pexels
   (`pick_video`/`pick_file`: غير مستعمل في نفس الفيديو، طوله يكفي، ارتفاعه الأقرب لـ 1920)، وإلا صورة.
   التحميل مخزّن في `media/broll/` لكل الفيديوهات. يُقطَّع طول المشهد إلى JPEG بـ 15fps و720×1280 في
   `media/videos/<id>/footage/` (يُحذف بعد الرسم)، ويُوضع في `captions[i].bg`.
   في القالب طبقتا `<img>` (`#fa`/`#fb`) بالتناوب: تبديل الإطار حسب الزمن، تلاشٍ متقاطع 0.35ث بين المشاهد،
   وتقريب/تحريك بطيء. `renderAt` يرجع Promise ينتظر `img.decode()` قبل اللقطة. `#footage` له `z-index: 0`
   (سياق تكديس خاص) حتى تبقى الطبقتان خلف المشاهد.
9. **الترجمة**: `groupWords` يقسم كلمات المشهد إلى عبارات (3 كلمات أو 17 حرفًا كحد أقصى، والفصل عند علامات الترقيم)،
   وتُعرض عبارة واحدة كبيرة (104px بإطار أسود)، والكلمة المنطوقة بلون `--accent` والقادمة باهتة.
10. **الصوت** (`app/services/soundtrack.py`): `mix` = الراوي + موسيقى (ملف من `assets/music` يُختار بثبات حسب id الفيديو،
   وإلا حلقة مولّدة بـ `aevalsrc` في `media/sound/`) مع `sidechaincompress` تحت الصوت وتلاشٍ في البداية والنهاية،
   + «ووش» (`anoisesrc` مفلتر) يبلغ ذروته عند بداية كل لقطة. كل ذلك بـ ffmpeg فقط، ثم يُمرَّر الناتج لـ `render_frames`.

### نمط الإنتاج (`Video.mode`)
عمود `mode` يختار طريقة الإنتاج: `motion` (موشن غرافيك، وهو وحده يستعمل `kind` و`format` ومحرر اللقطات)،
و`drama` (دراما أو كرتون)، و`race` (سباق أعمدة). الدراما والسباق عموديان دائمًا (`format = "vertical"`)، وقصتهما
تحمل `layout` الصيغة العمودية. نسخة قديمة من هذا الفرع كانت تخزن النمط في `kind`، و`db._add_missing_columns` ينقله إلى `mode`.

### الدراما التاريخية (`Video.mode == "drama"`)
- **السكربت** (`app/services/drama.py`): نص قابل للتعديل يُحلَّل بـ `parse` إلى `Drama(style, place, characters, shots)`.
  `problems` يرجع ما يمنع التوليد (لا لقطات، متكلم بلا سطر «الشخصية»)، ويمنع `advance` من مرحلة السكربت.
  `Drama.scenes()` يحوّل اللقطات إلى `Scene` فيعمل كود الصوت والتوقيت كما هو.
- **الأصوات**: `cast_voices` يعطي كل شخصية صوتًا مختلفًا (edge-tts عربي وأصوات ElevenLabs الجاهزة حسب «رجل كبير/شاب/امرأة/طفل»،
  أو رقم صوت ElevenLabs مباشرة)، ويمرّرها `jobs._ensure_voice` إلى `tts.synthesize_scenes(..., voices)`.
- **الصور والمقاطع** (`app/services/drama_media.py` + `app/services/fal.py`): صورة مرجعية لكل شخصية في الكادر (`FAL_IMAGE_MODEL`)،
  ثم صورة لكل لقطة من صور شخصياتها (`FAL_EDIT_MODEL`، مراجع data URI)، ثم مع `Video.animate` فيديو لكل لقطة (`FAL_VIDEO_MODEL`).
  طابور fal: POST ثم استطلاع `status_url` ثم `response_url`. اسم كل ملف فيه بصمة ما صنعه، فالتعديل يعيد ما تغيّر فقط، و`_prune` يحذف القديم.
  بدون `FAL_KEY`: `fal.placeholder_image`. `estimate` يحسب الحد الأعلى للتكلفة ويظهر في `to_dict().drama.cost`.
- **الرسم**: `motion.build_drama_story` (`mode: "drama"`)، وفي `motion.js` يخفي وضع الدراما المشاهد والشارة،
  ويعرض الصورة/المقطع بملء الشاشة (`poseFootage`، تلاشٍ 0.2ث) وسطري الترجمة (`poseSubtitle`) والعلامة المائية.
  المقطع الأقصر من اللقطة يثبت على آخر إطار (`broll.cut_frames(loop=False)`). الموسيقى `soundtrack.mix(mood="drama")` بلا «ووش».
- **أسلوب الكرتون** (`Video.genre == "cartoon"`، وسطر «النوع: كرتون» في السكربت هو المرجع عند الرسم): أسلوب صور افتراضي
  `CARTOON_STYLE` وبرومتات بلا «realistic»، و«اللهجة:» تختار أصوات edge من `DIALECTS` (والراوي أيضًا)، و`PITCH` يرفع نبرة
  الحيوانات الصغيرة ويفرّق بين شخصيتين على نفس الصوت (`edge_pitch` → `edge_tts.Communicate(pitch=)`). القالب يضع
  `body.cartoon` (ترجمة أعلى الشاشة، بلا علامة مائية)، والموسيقى `mood="cartoon"`. `ai.drama_script(genre=, dialect=)`.
- **أسلوب الإعلان** (`Video.genre == "ad"`، و«النوع: إعلان»): المنتج «شخصية» بوصف ثابت، فيمر بنفس مسار المراجع
  (`portrait_prompt` يطلب صورة منتج مرجعية، و`shot_prompt` يطلب الحفاظ على ألوانه ونقوشه). مفاتيح جديدة في `parse`:
  «الراوي:» (نوع صوت الراوي في `cast_voices`)، و«العلامة:/السعر:/الطلب:» → `Drama.brand/price/cta`، وحقل اللقطة
  «نص:» → `Shot.text`. `build_drama_story(end_card=)` يحملها، و`motion.js` (`poseAd`) يرسم `#adtitle` (حدود داكنة
  و`::after` بتدرج ذهبي من `data-text`) و`#endcard` على آخر لقطة (`body.ending` يخفي الترجمة). الموسيقى `mood="ad"`
  مع «ووش» عند بدايات اللقطات. `ai.drama_script(genre="ad")` يستعمل `AD_BRIEF`، و`texts.ad_template` مثال القفطان.
- **قبل وبعد** (`Video.genre == "beforeafter"`، «النوع: قبل وبعد»؛ `drama.ADS` يجمعه مع الإعلان): حقل اللقطة «قبل:» →
  `Shot.before`. `drama_media.make` يرسم `before_NN` بـ `before_prompt`، ثم `shot_NN` بـ `after_prompt` وصورة «قبل»
  مرجعًا (نفس الكادر)، ولا يحرّك هذه اللقطات؛ الخلفية `{"kind": "image", "src": بعد, "before": قبل}`. `jobs._render_drama`
  يمدّ لقطة المقارنة إلى 4.2ث على الأقل وآخر لقطة 1.2ث للبطاقة. في `motion.js`، `poseReveal` يضع صورة «قبل» في `#reveal`
  بنفس تحويل الطبقة (التقريب البطيء) ويقصّها بـ `clip-path` حسب موضع الفاصل `#rvline` (ثبات، نصف، ثبات، الباقي)،
  و`poseFootage` يُدخل لقطة المقارنة على صورة «قبل» حتى لا تظهر «بعد» قبل أوانها.
- **قاعدة البيانات**: أعمدة `mode` و`animate` و`genre` جديدة؛ `db._add_missing_columns` يضيفها لقاعدة موجودة (لأن `create_all` لا يعدّل الجداول).
  تغيير `animate` يلغي الفيديو فقط (الصوت يبقى).

### سباق الأعمدة (`Video.mode == "race"`)
- **البيانات** (`app/services/race.py`): `parse` يقرأ أسطر الإعداد (في أي مكان) ثم جدول CSV/TSV/«;»، عريض أو طويل
  (يُحوَّل)، مع أرقام عربية وفواصل آلاف، و`_fill` يكمل الفجوات. `errors` يمنع `advance` من مرحلة السكربت.
- **الأعلام**: `app/motion/flags/*.svg` (flag-icons، MIT) و`flags.json` (لون كل علم الغالب + أسماء الدول بالعربية
  والإنجليزية والفرنسية من CLDR + أسماء شائعة). يُعاد بناؤها بـ `uv run --with babel python scripts/build_flags.py <node_modules/flag-icons>`.
- **الرسم** (`app/motion/race.js`، `mode: "race"`): القيم خطية بين الفترات، والترتيب يُنعَّم بمتوسط الرتبة في آخر 0.3ث
  (فالتجاوز ينزلق) وكذلك حد المحور. الألوان الداكنة جدًا تُفتّح. `race.story` يحدد المدة (`INTRO` + فترات + `OUTRO`).
- **بلا صوت**: مرحلة الصوت تُتجاوز (`advance` لا يطلب صوتًا، و`voice` يُرفض بـ `no_voice`)، و`jobs._render_race`
  يصنع موسيقى بطول الفيديو (`soundtrack.mix(mood="race", volume=1.0)` على صمت).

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
uv run playwright install chromium     # مرة واحدة: متصفح الفيديو المتحرك
uv run uvicorn main:app --reload      # http://127.0.0.1:8000  (التوثيق: /docs)
uv run pytest                          # الاختبارات (تشمل رندر فيديو كلاسيكي ومتحرك قصير)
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
| `VIDEO_STYLE` | `motion` (الافتراضي) أو `classic` |
| `ACCENT_COLOR` | فارغ (الافتراضي): كل نوع فيديو بلونه. أو لون ثابت مثل `#E8744F` لكل الفيديوهات |
| `CHROMIUM_PATH` | اختياري: متصفح Chromium بدل متصفح Playwright (مثلًا إن اختلف إصداره) |
| `PEXELS_API_KEY` | يفعّل لقطات الفيديو الحقيقية خلف المشاهد. `BROLL=false` يوقفها مع وجود المفتاح |
| `FAL_KEY` | يفعّل صور الدراما وتحريكها عبر fal.ai. بدونه صور مؤقتة |
| `FAL_IMAGE_MODEL`, `FAL_EDIT_MODEL`, `FAL_VIDEO_MODEL` | نماذج fal.ai (افتراضيًا nano-banana و nano-banana/edit و Kling 2.1 standard) |
| `FAL_PARALLEL`, `FAL_IMAGE_COST`, `FAL_VIDEO_COST` | عدد الطلبات المتوازية، وأسعار التقدير المعروض |
| `MUSIC`, `MUSIC_VOLUME` | `auto` (ملفات `assets/music` وإلا موسيقى مولّدة) أو `off`؛ العلوّ قبل الخفض تحت الصوت (0.35) |
| `SFX`, `SFX_VOLUME` | مؤثر «ووش» عند تبدل اللقطات |
| `DATABASE_URL`, `MEDIA_DIR`, `CORS_ORIGINS` | قاعدة البيانات ومجلد الملفات المولّدة وCORS |

## مرجع الدوال والخدمات

| الملف | الدالة/المكوّن | الدور | المدخلات | المخرجات |
|---|---|---|---|---|
| `app/core/responses.py` | `ok`, `fail`, `AppError` | صيغة الرد الموحدة | بيانات/رمز خطأ | `{success,data,error,message}` |
| `app/services/studio.py` | `seed`, `get_studio`, `patch_studio` | إعدادات القناة والوكلاء والتكلفة والربط | Session، تعديل جزئي | dict |
| `app/services/texts.py` | `claude_md`, `produce_md`, `setup_prompt`, `agent_file`, `template_script` | توليد النصوص | studio | نص |
| `app/services/script_parser.py` | `parse_script` | السكربت ← مشاهد | نص | `list[Scene]` |
| `app/services/tts.py` | `synthesize_scenes` | صوت لكل مشهد مع سلسلة بدائل | مشاهد، مجلد | مسارات mp3، المزوّد المستعمل |
| `app/services/tts.py` | `words_from_alignment`, `estimate_words`, `load_words` | توقيت الكلمات لكل مقطع | توقيت الحروف / نص ومدة | `[{w,s,e}]` |
| `app/services/storyboard.py` | `design`, `automatic`, `sanitize_scene` | لقطات كل مشهد (Claude أو تلقائي) | مشاهد | `[{section, beats}]` |
| `app/services/shots.py` | `design`, `save_manual`, `timing`, `preview_story` | تخزين التصميم وتعديله يدويًا ومعاينته | فيديو، لقطات | لقطات، story |
| `app/services/race.py` | `parse`, `story`, `seconds_per_period`, `flag_for` | بيانات سباق الأعمدة | نص | `Race` / story |
| `app/motion/race.js` | `Race.setup`, `Race.pose` | رسم السباق داخل المتصفح | story، الزمن t | DOM |
| `app/services/drama.py` | `parse`, `problems`, `cast_voices`, `shot_prompt` | صيغة سكربت الدراما والأصوات والبرومتات | نص | `Drama` |
| `app/services/drama_media.py` | `make`, `estimate` | صور الشخصيات واللقطات ومقاطعها مع الحفظ | Drama، مدد، animate | خلفيات للقالب |
| `app/services/fal.py` | `run`, `image`, `video`, `placeholder_image` | عميل طابور fal.ai | برومت، مراجع | ملف |
| `app/services/broll.py` | `prepare`, `find`, `pick_video`, `cut_frames` | لقطات Pexels لكل مشهد | عبارات بحث، مدد | `[{kind, dir/src, ...} أو None]` |
| `app/services/soundtrack.py` | `mix`, `pick_music`, `sfx_track` | موسيقى مخفوضة تحت الصوت + مؤثرات | الراوي، المدة، بدايات اللقطات | WAV |
| `app/motion/render.py` | `build_story`, `mix_audio`, `render_frames`, `run_cli`, `available` | رسم الفيديو المتحرك | لقطات، كلمات، مدد | MP4 |
| `app/motion/motion.js` | `setup`, `renderAt` | القالب المتحرك داخل المتصفح | story، الزمن t | DOM |
| `app/services/frames.py` | `draw_scene` | رسم صورة 1080×1920 للمشهد | نص الشاشة والتعليق | PNG |
| `app/services/render.py` | `encode_segment`, `concat_segments` | ffmpeg: مقطع لكل مشهد (تقريب بطيء + fade) ثم الدمج | صور + صوت | MP4 |
| `app/services/jobs.py` | `start`, `_voice`, `_render` | مهام خلفية، تحدّث `job_*` على الفيديو | id | — |
| `app/services/videos.py` | `advance`, `approve_video`, `schedule`, ... | قواعد الانتقال بين المحطات | Video | Video |
| `app/services/ai.py` | `ideas`, `script` | المسوّق والكاتب عبر Claude | CLAUDE.md، عنوان | أفكار / سكربت |
| `frontend/src/hooks/useApi.js` | `useVideos`, `useVideoAction`, ... | TanStack Query، استطلاع كل ثانية أثناء التوليد | — | — |
| `frontend/src/components/StageAction.jsx` | `StageAction` | صندوق الإجراء لكل محطة، ومنه مشغّل الفيديو | video | JSX |

نقاط الـ API: `GET/PATCH /api/studio`، `GET /api/studio/texts`، `GET /api/studio/files/{CLAUDE.md|produce.md}`،
`GET/POST /api/videos`، `PATCH/DELETE /api/videos/{id}`، و`POST /api/videos/{id}/{template|advance|back|voice|render|approve-video|schedule|reopen|restore}`، وتصميم اللقطات: `GET/PUT /api/videos/{id}/storyboard`، `POST …/storyboard/preview` (بلا حفظ)، `POST …/storyboard/regenerate`،
`POST /api/ai/ideas`، `POST /api/ai/videos/{id}/script`، `GET /api/meta`، `GET /api/health`.

## نقاط التدخل اليدوي

| ماذا | أين بالضبط | متى | مثال |
|---|---|---|---|
| مفتاح Claude | `backend/.env` → `ANTHROPIC_API_KEY` | لتفعيل أزرار Claude | `ANTHROPIC_API_KEY=sk-ant-...` |
| مفتاح ElevenLabs والصوت | `backend/.env` → `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` | لصوت أجود من edge-tts | — |
| تغيير قاعدة البيانات | `backend/.env` → `DATABASE_URL` | الإنتاج | `postgresql+psycopg://...` (أضف `uv add psycopg[binary]`) |
| CORS للإنتاج | `backend/.env` → `CORS_ORIGINS` | نشر الواجهة على نطاق آخر | `["https://studio.example.com"]` |
| عنوان الـ API للواجهة | `frontend/.env` → `VITE_API_URL` | الواجهة على نطاق آخر | `https://api.example.com` |
| صيغة جديدة | `backend/app/services/formats.py`: مدخل في `FORMATS` (المقاس زوجي، المنصات، `motion`، `classic`). `test_formats.py` يتحقق أن التخطيط داخل الإطار | مقاس لمنصة أخرى | `"story": {"size": (1080, 1920), ...}` |
| نوع فيديو جديد (قالب) | `backend/app/services/kinds.py`: مدخل في `KINDS` (الاسم، المشاهد، توجيه الكاتب والمصمم، `auto`، `theme`). الواجهة تقرؤه من `/api/meta`، وأيقونته اسم من `app/motion/icons.json` (تُبنى بـ `scripts/build_icons.mjs`). للمستخدم: «قالب جديد» في صفحة القناة بلا كود | نوع محتوى جديد للقناة | `"recipe": {"name": "وصفة", "scenes": [...], ...}` |
| شكل الفيديو المتحرك | `backend/app/motion/motion.css` (ألوان، أحجام) و`motion.js` (`BUILD`/`POSE` لكل نوع، `ENTER`, `EXIT`, `SPEED`) | تخصيص هوية القناة | `ACCENT_COLOR=#4F8CE8` في `.env` |
| نوع لقطة جديد | `motion.js` (`BUILD.x` و`POSE.x`) + `storyboard.py` (`TYPES`, `sanitize`) + وصفه في `ai.storyboard` | — | — |
| أيقونات أخرى | `backend/scripts/build_icons.mjs` (`NAMES`) ثم `node backend/scripts/build_icons.mjs` | — | — |
| شكل المشاهد الكلاسيكية | `backend/app/services/frames.py` (`ACCENTS`, `draw_scene`) | — | — |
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
