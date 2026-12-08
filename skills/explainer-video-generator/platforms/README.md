# استعمال المهارة في منصات أخرى

- **Claude (Claude Code / claude.ai):** ضعي المجلد في `~/.claude/skills/explainer-video-generator/` أو داخل `.claude/skills/` في المشروع.
- **ChatGPT (GPT مخصص):** الصقي محتوى `SKILL.md` (بدون رأس YAML) في التعليمات، وارفعي `scripts/build_short.py` و`scripts/short.css` كملفات معرفة. فعّلي Code Interpreter لكتابة spec.json. التصدير يتم محلياً لأن ChatGPT لا يشغّل HyperFrames.
- **Gemini (Gem أو Gemini CLI):** في Gem الصقي التعليمات نفسها. في Gemini CLI ضعي `SKILL.md` في `GEMINI.md` بالمشروع، فيشغّل الأوامر مثل Claude Code.
- **Qwen (Qwen Code / Qwen Chat):** في Qwen Code انسخي `SKILL.md` إلى `QWEN.md`. في Qwen Chat الصقيه كتعليمات نظام.
- **أي وكيل آخر يدعم AGENTS.md:** انسخي `SKILL.md` إلى `AGENTS.md`.

المتطلبات المحلية للتصدير: Node 22 أو أحدث، وFFmpeg، ثم `npm i hyperframes gsap@3`.
