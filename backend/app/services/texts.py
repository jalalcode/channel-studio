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


def template_script(studio: dict[str, Any], title: str) -> str:
    c = studio["channel"]
    n = int(c.get("len") or 45)
    a, b = round(n * 0.35), round(n * 0.75)
    first = " ".join(title.split()[:2])
    return (
        f"مشهد 1 (0-2ث): {title}؟ خلني أوريك | على الشاشة: {first}\n"
        f"مشهد 2 (2-{a}ث): المشكلة اللي يواجهها الكل… | على الشاشة: المشكلة\n"
        f"مشهد 3 ({a}-{b}ث): الحل خطوة بخطوة… | على الشاشة: الحل\n"
        f"مشهد 4 ({b}-{n - 3}ث): النتيجة… | على الشاشة: النتيجة\n"
        f"مشهد 5 ({n - 3}-{n}ث): {c['cta']}"
    )


def drama_template(studio: dict[str, Any], title: str) -> str:
    """A small drama to start from: the format, two characters and a narrator."""
    return (
        "الأسلوب: cinematic photorealistic film still, ancient Middle East, warm golden sunlight, shallow depth of field\n"
        "المكان: a sandy arena surrounded by tall sandstone balconies with red banners and a watching crowd\n"
        "الشخصية الملك: man in his 60s, grey beard, stern face, golden crown, crimson robe with gold embroidery | صوت: رجل كبير\n"
        "الشخصية الشاب: man in his 20s, curly black hair, short beard, torn brown linen tunic, iron chains on wrists | صوت: رجل شاب\n"
        f"لقطة 1 [واسعة] الراوي: {title} | صورة: the crowded arena, the young man kneeling in the sand between two guards | حركة: slow push in, crowd moving | مع: الشاب\n"
        "لقطة 2 [قريبة] الملك: لماذا تقف أمامي هكذا؟ | EN: Why do you stand before me like this? | صورة: the king leaning over the balcony, pointing down angrily | حركة: the king points and shouts\n"
        "لقطة 3 [قريبة] الشاب: لأن الحق لا يركع | EN: Because the truth does not kneel | صورة: the young man raising his head, looking up with calm courage | حركة: he slowly lifts his head\n"
        "لقطة 4 [متوسطة] الملك: أغلقوا الأبواب | EN: Close the gates | صورة: the king turning away from the balcony, his robe flowing | حركة: the king turns and walks away\n"
        "لقطة 5 [واسعة] الراوي: وكانت تلك بداية الحكاية | EN: And that was where the story began | صورة: the young man standing alone in the empty arena at sunset | حركة: slow pull back"
    )
