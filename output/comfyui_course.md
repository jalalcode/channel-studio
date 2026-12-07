# دورة ComfyUI لتوليد الفيديو: من الصفر إلى الاحتراف

> الأدوات الجاهزة لهذه الدورة في مجلد [`comfyui/`](../comfyui/README.md).
> أسماء العقد والنماذج تتغير بين نسخ ComfyUI، لذلك اعتمد على القوالب الرسمية (**Browse Templates**)
> وصدّر منها ملف الـ API بنفسك.

| المستوى | الدرس | الموضوع |
|---|---|---|
| مبتدئ | 1 | ما هو ComfyUI |
| مبتدئ | 2 | التثبيت ومجلدات النماذج |
| مبتدئ | 3 | الواجهة وأول صورة |
| متوسط | 4 | نوعا ملفات JSON |
| متوسط | 5 | فيديو من نص (T2V) |
| متوسط | 6 | فيديو من صورة (I2V) |
| متقدم | 7 | فيديو من فيديو عادي (V2V) |
| متقدم | 8 | التشغيل عبر API وبايثون |
| احترافي | 9 | توليد دفعات من ملف JSON |
| احترافي | 10 | السرعة والجودة |
| احترافي | 11 | حل المشاكل ومشروع التخرج |

---

## 1. ما هو ComfyUI؟

واجهة تبني فيها عملية التوليد من **عُقد (Nodes)** مترابطة، ويسمى المخطط كله **Workflow** ويُحفظ في ملف JSON.

```
[تحميل النموذج] → [الوصف] → [KSampler] → [VAE Decode] → [حفظ الفيديو]
```

- **Diffusion model**: النموذج الذي يولّد.
- **Text encoder (CLIP / T5)**: يحوّل النص إلى صيغة يفهمها النموذج.
- **VAE**: يحوّل بين الصورة والـ Latent.
- **Latent**: صورة مضغوطة يعمل عليها النموذج.
- **KSampler**: ينفّذ التوليد (seed، steps، cfg).

## 2. التثبيت

| الاستعمال | ذاكرة كرت الشاشة |
|---|---|
| صور | 6GB فأكثر |
| فيديو خفيف (Wan 1.3B، LTX) | 8GB |
| Wan 2.2 14B بنسخة GGUF أو fp8 | 12 إلى 16GB |
| جودة عالية | 24GB فأكثر |

**Windows:** حمّل ComfyUI Desktop أو Portable من `github.com/comfyanonymous/ComfyUI`، ثم شغّل `run_nvidia_gpu.bat`،
وافتح `http://127.0.0.1:8188`.

**يدويًا:**
```bash
git clone https://github.com/comfyanonymous/ComfyUI && cd ComfyUI
python -m venv venv && venv\Scripts\activate        # Linux: source venv/bin/activate
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
python main.py        # --lowvram للأجهزة الضعيفة، و--listen 0.0.0.0 للوصول من جهاز آخر
```

**ComfyUI-Manager** (يأتي مدمجًا في النسخ الحديثة): يثبّت العقد الناقصة بنقرة.

```
models/
├── checkpoints/       نماذج الصور الكاملة
├── diffusion_models/  نماذج الفيديو (Wan, LTX, Hunyuan)
├── text_encoders/     umt5, t5xxl, clip_l
├── vae/
├── loras/
├── clip_vision/
└── upscale_models/
```

## 3. الواجهة وأول صورة

**Workflow ← Browse Templates ← Text to Image** ثم `Ctrl+Enter`.

| إعداد KSampler | المعنى | بداية |
|---|---|---|
| seed | نفس البذرة = نفس النتيجة | أي رقم |
| steps | عدد الخطوات | 20 إلى 30 |
| cfg | مدى الالتزام بالوصف | 5 إلى 7 (والفيديو 4 إلى 6) |
| sampler / scheduler | الخوارزمية | euler أو uni_pc / simple |
| denoise | 1 توليد كامل، وأقل من 1 تعديل على موجود | 1.0 |

- نقر مزدوج على مساحة فارغة: البحث عن عقدة.
- سحب ملف JSON أو صورة أو فيديو مولَّد إلى الواجهة: يفتح الـ workflow المحفوظ بداخله.

## 4. نوعا ملفات JSON (درس محوري)

| | ملف الواجهة (UI) | ملف الـ API |
|---|---|---|
| مصدره | Workflow ← Save / Export | Workflow ← **Export (API)** |
| فيه | `nodes` و`links` ومواقع العقد | عقد مرقّمة، لكل منها `class_type` و`inputs` |
| استعماله | الفتح في الواجهة | الإرسال إلى `/prompt` والأتمتة |

```json
"8": { "class_type": "KSampler", "_meta": {"title": "SAMPLER"},
       "inputs": { "seed": 123, "steps": 30, "cfg": 6,
                   "model": ["4", 0], "positive": ["5", 0] } }
```
`["4", 0]` تعني: المخرج رقم 0 من العقدة رقم 4.

**القاعدة الذهبية:** لا تكتب ملف API من الصفر. ابنِ الـ workflow في الواجهة وجرّبه، ثم صدّره، وغيّر بعد ذلك القيم فقط.

## 5. فيديو من نص (Text → Video)

| النموذج | الميزة | الإطارات |
|---|---|---|
| Wan 2.1 / 2.2 | أفضل جودة وحركة مفتوحة المصدر | 4n+1 (33، 49، 81)، بسرعة 16fps (و24fps لنموذج 5B) |
| LTX-Video | سريع جدًا | 8n+1، بسرعة 24fps |
| HunyuanVideo | سينمائي لكنه ثقيل | |

```
UNETLoader → ModelSamplingSD3 ─┐
CLIPLoader → CLIPTextEncode +/−├→ KSampler → VAEDecode → CreateVideo → SaveVideo
EmptyHunyuanLatentVideo ───────┘
```
مثال جاهز: [`comfyui/workflows/wan_t2v_api.json`](../comfyui/workflows/wan_t2v_api.json).

**كتابة الوصف:** الموضوع + الحركة + المكان + الإضاءة + حركة الكاميرا + الأسلوب.
```
An old man in a turban walks slowly through a crowded market, warm morning light,
tracking shot following him, cinematic, 35mm film
```
حركات الكاميرا المفيدة: `slow pan left`، `dolly in`، `tracking shot`، `aerial drone shot`، `static camera`.

## 6. فيديو من صورة (Image → Video)

- قالب **Wan 2.2 Image to Video** (أو 5B TI2V للأجهزة المتوسطة).
- `Load Image` ← `WanImageToVideo` / `Wan22ImageToVideoLatent` ← KSampler.
- Wan 2.2 14B فيه نموذجان: `high_noise` للخطوات الأولى (الحركة العامة)، ثم `low_noise` للأخيرة (التفاصيل)، كلاهما بـ `KSamplerAdvanced`.
- صِف **الحركة** فقط: `she turns her head and smiles, hair moving in the wind, slow zoom in`.
- **First-Last Frame**: صورة بداية وصورة نهاية، فيولّد الحركة بينهما.

## 7. فيديو من فيديو عادي (Video → Video)

العقد المطلوبة: **ComfyUI-VideoHelperSuite** (أو `LoadVideo` من النواة) و**comfyui_controlnet_aux**.

**الطريقة البسيطة (denoise):**
```
VHS_LoadVideo → VAEEncode → KSampler (denoise 0.4–0.7) → VAEDecode → VHS_VideoCombine
```

**الطريقة الاحترافية (Wan VACE + تحكم):**
```
فيديوك → DWPose (الجسم) / Depth Anything (العمق) / Canny (الحواف)
       → WanVaceToVideo + صورة مرجعية + وصف
       → KSampler → TrimVideoLatent → VAEDecode → VHS_VideoCombine (+ صوت الأصل)
```

| إعداد VHS_LoadVideo | القيمة |
|---|---|
| force_rate | 16 لنموذج Wan (و24 لنموذج LTX) |
| frame_load_cap | بصيغة 4n+1، مثل 81 |
| skip_first_frames | لبدء التحويل من منتصف الفيديو |
| custom_width/height | 832×480 أو 480×832 |

| نوع الفيديو | التحكم الأنسب |
|---|---|
| شخص يرقص أو يتكلم | DWPose |
| حركة كاميرا | Depth |
| منتج أو شعار | Canny |

الفيديو الطويل يُقسَّم إلى مقاطع من 81 إطارًا عبر `skip_first_frames`، مع نفس البذرة ونفس الصورة المرجعية في كل المقاطع.
وفي `scenes.json` يكفي أن تكرر المشهد بقيم مختلفة لـ `skip_frames` (0، 81، 162…).

## 8. التشغيل عبر API وبايثون

| الطلب | الوظيفة |
|---|---|
| `POST /prompt` | إرسال workflow |
| `GET /history/{id}` | الحالة والمخرجات |
| `GET /view?filename=&subfolder=&type=output` | تحميل الناتج |
| `POST /upload/image` | رفع صورة أو فيديو إلى مجلد input |
| `GET /object_info` | كل العقد ومدخلاتها |
| `ws://…/ws?clientId=` | متابعة التقدم مباشرة |

```python
from comfy_client import ComfyClient, load_workflow, set_input

wf = load_workflow("workflows/wan_t2v_api.json")
set_input(wf, "POSITIVE_PROMPT", ["text"], "A falcon flying over Marrakech at dawn")
set_input(wf, "SAMPLER", ["seed"], 42)
ComfyClient().run(wf, "renders/test")
```
**نصيحة:** أعطِ العقد المهمة عناوين ثابتة مثل `POSITIVE_PROMPT` و`SAMPLER`، وابحث عنها بالعنوان (`_meta.title`) لا بالرقم.

## 9. توليد دفعات من ملف JSON

راجع [`comfyui/README.md`](../comfyui/README.md):
```powershell
python batch.py scenes.json
```
يولّد كل مشهد بحسب نوعه (t2v أو i2v أو v2v)، ويتخطى المشاهد الجاهزة، ثم يجمع الكل بـ ffmpeg مع الصوت.

## 10. السرعة والجودة

| التقنية | الفائدة |
|---|---|
| نماذج GGUF (Q4/Q5/Q8) عبر `ComfyUI-GGUF` | تشغيل Wan 14B على 8 إلى 12GB |
| fp8 | نصف الذاكرة تقريبًا |
| LoRA التسريع (lightx2v / CausVid) | 4 إلى 8 خطوات مع cfg=1 |
| TeaCache / SageAttention | تسريع من 1.5 إلى 2 مرة |
| `--lowvram`، `--reserve-vram 2` | عند أخطاء الذاكرة |

**سلسلة تحسين الجودة:** 480p بسرعة 16fps ← تنعيم الحركة بـ RIFE/FILM إلى 32fps ← تكبير الدقة بـ 4x-UltraSharp أو RealESRGAN ← VHS_VideoCombine (crf 18).

**LoRA:** تُوضع في `models/loras/` وتُحمَّل بعقدة `LoraLoaderModelOnly`، بقوة بين 0.6 و1.0.

**ثبات الشخصية:** صورة مرجعية واحدة، ووصف ثابت للشخصية في كل مشهد، أو LoRA مدرَّبة عليها.

**التنظيم:** استعمل Subgraphs، واحفظ لكل workflow نسختي `_ui.json` و`_api.json` في Git.

## 11. حل المشاكل

| المشكلة | الحل |
|---|---|
| CUDA out of memory | صغّر الدقة أو عدد الإطارات، أو استعمل GGUF أو fp8 أو `--lowvram` |
| عقد حمراء | Manager ← Install Missing Custom Nodes، ثم إعادة التشغيل |
| `Value not in list` | الملف غير موجود في مجلده، أو اسمه مختلف |
| فيديو بلا حركة | أفعال حركة في الوصف، وshift أعلى، وcfg أقل |
| تشوّه أو "غليان" | خطوات أكثر، وإطارات بصيغة 4n+1، وأبعاد من مضاعفات 16 |
| `/prompt` يرجع 400 | أرسلت ملف الواجهة بدل ملف الـ API، أو فيه مدخل ناقص |
| ألوان باهتة في V2V | denoise أقل، أو عقدة Color Match |

## مشروع التخرج

فيديو من 30 ثانية لقصة تاريخية فيه 6 مشاهد في `scenes.json`: ثلاثة t2v للأماكن، واثنان i2v للشخصيات،
وواحد v2v من فيديو صورته بنفسك. يُولَّد كله بأمر `batch.py` واحد، مع تنعيم الحركة إلى 32fps وتكبير الدقة إلى 1080p وتعليق صوتي.

| الأسبوع | الدروس |
|---|---|
| 1 | 1 إلى 4 |
| 2 | 5 و6 |
| 3 | 7 |
| 4 | 8 إلى 11 والمشروع |
