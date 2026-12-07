# استوديو القناة

مكتب إنتاج لقناة فيديوهات قصيرة: فكرة ← سكربت ← اعتماد ← صوت ← **رندر ومشاهدة** ← جدولة.
الـ backend بـ Python (FastAPI + SQLite) يولّد فيديو MP4 عمودي حقيقي، والواجهة بـ React تعرضه لك
لتشاهده وتوافق عليه **قبل** أن تُفتح الجدولة.

## التشغيل

المتطلبات: Python 3.12 و[uv](https://docs.astral.sh/uv/) وNode 20+ و**ffmpeg** في PATH.

```bash
cd backend && cp .env.example .env && uv sync && uv run playwright install chromium && uv run uvicorn main:app --reload
```

`playwright install chromium` مرة واحدة فقط: الفيديو المتحرك يُرسم إطارًا إطارًا داخل متصفح Chromium.
بدونه يولّد التطبيق الفيديو الكلاسيكي (صورة ثابتة لكل مشهد).

```bash
cd frontend && npm install && npm run dev
```

افتح http://localhost:5173. للتشغيل بأمر واحد: `npm run build` في `frontend/` ثم شغّل الـ backend وافتح http://localhost:8000.

التفاصيل: [دليل المطور](output/developer_guide.md) · [دليل المستخدم](output/user_manual.md)

## مهارات الوكلاء

- [صانع الكتب EPUB](skills/epub-book-creator/README.md): مهارة لـ Claude وChatGPT وGemini وQwen وغيرها،
  تكتب كتابًا كاملًا من عنوان واحد (المخطط أولًا ثم مرحلة بمرحلة) وتصمم غلافه حسب تصنيفه وتبني ملف EPUB 3،
  ومعه عند الطلب النسخة الورقية PDF (الصفحات والغلاف الكامل) لأمازون KDP.
  للحزم: `cd skills && python package_skill.py`.
