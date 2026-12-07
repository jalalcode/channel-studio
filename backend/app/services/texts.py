"""Builds CLAUDE.md, the agent files, the /produce command and the setup prompt."""
from typing import Any


def _forbid(channel: dict[str, Any]) -> list[str]:
    return [s.strip() for s in str(channel.get("forbid") or "").split("\n") if s.strip()]


def claude_md(studio: dict[str, Any]) -> str:
    c = studio["channel"]
    forb = "\n".join(f"- ✕ {f}" for f in _forbid(c)) or "- (لا شيء)"
    return f"""# CLAUDE.md · {c['name']}

## القناة
- المجال: {c['niche']}
- المنصات: TikTok · YouTube Shorts
- الفيديو: عمودي 9:16، مدته {c['len']} ثانية

## الصوت والأسلوب
- اللهجة: {c['dialect']}
- النبرة: {c['tone']}
- الجمهور: {c['audience']}

## الممنوعات
{forb}

## قواعد الإنتاج
- كل فيديو يبدأ بخطاف في أول ثانيتين
- جملة واحدة لكل مشهد، وكلمة مفتاحية على الشاشة
- الختام دائمًا: «{c['cta']}»
- لا يُنشر أي فيديو قبل اعتمادي في مرحلة «اعتماد» من /produce
- لا يُجدول أي فيديو قبل أن أشاهد النسخة المولّدة وأوافق عليها
- المفاتيح تُقرأ من أسرار البيئة فقط، ولا تُكتب في أي ملف"""


def agent_file(studio: dict[str, Any], agent: dict[str, Any]) -> str:
    return (
        f"---\nname: {agent['k']}\ndescription: {agent['n']} في فريق قناة {studio['channel']['name']}\n---\n"
        f"{agent['r']}\nاقرأ CLAUDE.md والتزم به قبل أي عمل."
    )


def produce_md(studio: dict[str, Any]) -> str:
    return f"""---
description: أنتج فيديو قصير من الفكرة إلى الجدولة
---
الفكرة:
$ARGUMENTS

1. فكرة: وكيل marketer يصيغ الفكرة كعنوان واحد، أو يقترح فكرة إن كانت فارغة.
2. سكربت: وكيل writer يكتب السكربت حسب CLAUDE.md (مدة {studio['channel']['len']} ثانية).
3. اعتماد: اعرض العنوان والسكربت ثم توقّف. لا تكمل حتى أكتب «معتمد».
4. صوت: ولّد التعليق الصوتي (المفتاح من أسرار البيئة) واحفظه في public/audio.
5. رندر: وكيل designer يبني المشاهد ويرندر out/<slug>.mp4، ثم اعرض لي الفيديو وتوقّف حتى أشاهده وأكتب «موافق».
6. جدولة: وكيل publisher يكتب الوصف والهاشتاقات ويجدول عبر Metricool على TikTok وYouTube.

بعد كل مرحلة اكتب سطرًا واحدًا بما تم."""


def setup_prompt(studio: dict[str, Any], first_idea: str | None) -> str:
    agents = "\n".join(f"   - {a['k']}.md ({a['n']}): {a['r']}" for a in studio["agents"])
    return f"""أنت فريق إنتاج قناتي «{studio['channel']['name']}». نفّذ التالي في هذا المستودع:

1. جهّز قالب فيديو عمودي 1080x1920.
2. ركّب مهارات الموشن والمحتوى في .claude/skills/.
3. سوّ أربعة وكلاء في .claude/agents/:
{agents}
4. اكتب CLAUDE.md بهذا المحتوى بالضبط:

{claude_md(studio)}

5. أنشئ الأمر /produce في .claude/commands/produce.md بهذا المحتوى:

{produce_md(studio)}

6. اعمل commit وادفع التغييرات، ثم جرّب: /produce {first_idea or 'فكرة تجريبية'}"""

