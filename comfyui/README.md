# مصنع الفيديو بـ ComfyUI

أدوات تشغّل ComfyUI من ملف JSON: تكتب المشاهد في ملف واحد، فيولّد السكربت كل مشهد
(من نص، أو من صورة، أو من فيديو عادي)، ثم يجمعها في فيديو واحد مع الصوت إن وُجد.

الشرح الكامل للدورة في [output/comfyui_course.md](../output/comfyui_course.md).

## المحتوى

| الملف | الدور |
|---|---|
| `comfy_client.py` | الاتصال بـ ComfyUI: إرسال الـ workflow، والانتظار، ورفع الملفات، وتحميل النتائج |
| `batch.py` | يقرأ ملف المشاهد ويولّدها واحدًا تلو الآخر ثم يجمعها |
| `workflows/wan_t2v_api.json` | workflow جاهز: نص ← فيديو بنموذج Wan 2.1 (1.3B) |
| `scenes.example.json` | مثال لملف المشاهد |
| `tests/` | اختبارات بخادم ComfyUI وهمي |

يكفي Python 3.10 أو أحدث، دون أي مكتبة إضافية. أما ffmpeg فلازم فقط لجمع المشاهد.

## التشغيل (Windows / PowerShell)

1. شغّل ComfyUI وتأكد أنه يفتح على http://127.0.0.1:8188
2. ضع ملفات النموذج في مجلداتها:
   - `wan2.1_t2v_1.3B_fp16.safetensors` في `ComfyUI\models\diffusion_models`
   - `umt5_xxl_fp8_e4m3fn_scaled.safetensors` في `ComfyUI\models\text_encoders`
   - `wan_2.1_vae.safetensors` في `ComfyUI\models\vae`
3. ثم:

```powershell
cd comfyui
copy scenes.example.json scenes.json     # عدّل المشاهد كما تريد
python batch.py scenes.json --dry-run    # تجربة دون ComfyUI: يكتب ملفات الـ API الجاهزة
python batch.py scenes.json              # التوليد الفعلي
```

تجد النتائج في `comfyui\renders\<id>\`، والفيديو المجمَّع في `comfyui\renders\final.mp4`.

### الخيارات

| الخيار | الوظيفة |
|---|---|
| `--only s01,s03` | توليد مشاهد معيّنة فقط |
| `--force` | إعادة توليد مشهد سبق توليده (تُتخطّى المشاهد المكتملة تلقائيًا) |
| `--server http://IP:8188` | ComfyUI على جهاز آخر أو في السحابة |
| `--out مجلد` | مجلد النتائج |
| `--no-concat` | عدم جمع المشاهد |
| `--dry-run` | إعداد ملفات الـ API فقط دون إرسالها |

إذا فشل مشهد، أصلحه وأعد تشغيل الأمر نفسه، فيتخطى السكربت المشاهد الجاهزة.
لا يُجمع الفيديو النهائي إلا إذا نجحت كل المشاهد.

## ملف المشاهد

```json
{
  "defaults":  { "mode": "t2v", "width": 832, "height": 480, "frames": 81, "fps": 16,
                 "steps": 30, "cfg": 6, "frame_multiple": 4 },
  "workflows": { "t2v": "workflows/wan_t2v_api.json",
                 "i2v": "workflows/wan_i2v_api.json",
                 "v2v": "workflows/wan_vace_v2v_api.json" },
  "negative":  "blurry, low quality, watermark",
  "audio":     "voice.mp3",
  "scenes": [
    { "id": "s01", "prompt": "Dawn over an ancient city, aerial shot", "seed": 101 },
    { "id": "s02", "mode": "i2v", "image": "inputs/hero.png", "prompt": "he turns and smiles" },
    { "id": "s03", "mode": "v2v", "video": "inputs/me_walking.mp4", "skip_frames": 0,
      "prompt": "an Arab knight in armor walking in an Andalusian street",
      "overrides": { "REF_IMAGE": { "image": "knight.png" } } }
  ]
}
```

- قيم `defaults` تنطبق على كل المشاهد، وما يُكتب في المشهد نفسه يتقدّم عليها.
- `frame_multiple: 4` يصحّح عدد الإطارات تلقائيًا إلى صيغة 4n+1 كما يتطلب Wan (استعمل 8 لنموذج LTX).
- `seed` اختياري، وإن غاب يُختار عشوائيًا ويُطبع لتعيد استعماله إن أعجبك المشهد.
- `image` و`video` ملفات على جهازك، يرفعها السكربت إلى ComfyUI تلقائيًا.
- `audio` اختياري، ويُركّب على الفيديو المجمَّع.

## إضافة workflow خاص بك (i2v أو v2v أو غيرهما)

السكربت يجد العقد **بعناوينها** لا بأرقامها. لذلك:

1. افتح القالب في ComfyUI (Browse Templates، مثل *Wan 2.2 Image to Video* أو *Wan VACE*) وجرّبه حتى يعمل.
2. غيّر عنوان العقد المهمة (زر يمين على العقدة ← Title) إلى هذه الأسماء:

| العنوان | العقدة | ما يضبطه السكربت |
|---|---|---|
| `POSITIVE_PROMPT` | CLIP Text Encode (الوصف) | `prompt` |
| `NEGATIVE_PROMPT` | CLIP Text Encode (السلبي) | `negative` |
| `SAMPLER` | KSampler / KSamplerAdvanced (يمكن عنونة أكثر من عقدة) | `seed`، `steps`، `cfg`، `denoise` |
| `LATENT` | عقدة الأبعاد (EmptyHunyuanLatentVideo، WanImageToVideo…) | `width`، `height`، `frames` |
| `VIDEO_OUT` | CreateVideo / VHS_VideoCombine | `fps` |
| `SAVE` | SaveVideo / VHS_VideoCombine | اسم الملف الناتج |
| `INPUT_IMAGE` | Load Image | `image` |
| `INPUT_VIDEO` | VHS_LoadVideo / Load Video | `video`، و`frames` و`fps` و`width/height` و`skip_frames` |

3. صدّره بـ **Workflow ← Export (API)** إلى مجلد `workflows/` وضع اسمه في `"workflows"`.

أي عقدة أخرى تضبطها بـ `overrides` باستعمال عنوانها، مثل
`"overrides": {"Shift": {"shift": 5}}`.

> ⚠️ ملف **Save** العادي لا يصلح لهذا الغرض، إذ يرفضه السكربت برسالة واضحة. يلزمك ملف **Export (API)** حصرًا.

## رسائل الأخطاء

| الرسالة | المعنى |
|---|---|
| `Cannot reach ComfyUI` | ComfyUI غير مشغَّل، أو يعمل على عنوان مختلف (استعمل `--server`) |
| `Value not in list: unet_name` | ملف النموذج غير موجود في مجلده، أو اسمه مختلف |
| `is a UI workflow, not an API workflow` | صدّر الملف بـ Export (API) |
| `'frames' not applied: no node titled LATENT` | لم تعطِ عقدة الأبعاد العنوان المطلوب |
| `Generation failed: ...` | خطأ أثناء التوليد، والتفاصيل في نافذة ComfyUI (غالبًا نفاد ذاكرة كرت الشاشة) |

## الاختبارات

```powershell
cd comfyui
python -m unittest discover -s tests
```
