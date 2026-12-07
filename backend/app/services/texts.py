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


def race_template(studio: dict[str, Any], title: str) -> str:
    """Sample data to start from (clearly marked: replace it with real figures and their source)."""
    return (
        f"العنوان: {title}\n"
        "الوصف: مثال بأرقام تجريبية\n"
        "الوحدة: مليون زائر\n"
        "المصدر: أرقام تجريبية، استبدلها ببيانات حقيقية ومصدرها\n"
        "الأعمدة: 10\n"
        "الختام: هل بلدك هنا؟ | أخبرني ماذا تريد أن ترى بعد | شارك وعلّق لدعمي\n"
        "البيانات:\n"
        "الاسم,2000,2005,2010,2015,2020\n"
        "فرنسا,77,75,77,84,40\n"
        "إسبانيا,46,55,52,68,19\n"
        "الولايات المتحدة,51,49,60,77,19\n"
        "الصين,31,47,56,57,8\n"
        "إيطاليا,41,36,43,51,25\n"
        "تركيا,10,20,31,39,16\n"
        "المكسيك,21,22,23,32,24\n"
        "ألمانيا,19,21,27,35,12\n"
        "المملكة المتحدة,23,28,28,34,11\n"
        "تايلاند,10,12,16,30,7\n"
        "المغرب,4,6,9,10,3\n"
        "مصر,5,8,14,9,4\n"
        "الإمارات,4,8,10,14,7\n"
        "السعودية,7,9,11,18,4\n"
    )


def cartoon_template(studio: dict[str, Any], title: str) -> str:
    """A cute talking-animal short in the channel's dialect (Moroccan Darija by default)."""
    dialect = studio.get("channel", {}).get("dialect") or "مغربية"
    return (
        "النوع: كرتون\n"
        f"اللهجة: {dialect}\n"
        "المكان: a rainy city street in autumn, wet cobblestones, puddles, falling orange leaves, blurred shop lights\n"
        "الشخصية القطة: small fluffy orange tabby kitten, big green eyes, yellow raincoat with hood and buttons, "
        "yellow rubber boots | صوت: قطة صغيرة\n"
        f"لقطة 1 [واسعة] القطة: {title} 😻 | صورة: the kitten standing in a puddle, waving at the camera | حركة: she waves and smiles\n"
        "لقطة 2 [قريبة] القطة: شوفو شنو كاين اليوم! | صورة: close-up of the kitten looking surprised | حركة: her eyes go wide\n"
        "لقطة 3 [متوسطة] القطة: الشتا كتصب وأنا فرحانة 🌧️ | صورة: the kitten jumping in the puddle, water splashing | حركة: she jumps and splashes\n"
        "لقطة 4 [من تحت] القطة: كوكو كوكو ميمي | صورة: the yellow boots stomping in the water | حركة: boots stomp to the rhythm\n"
        "لقطة 5 [متوسطة] القطة: تابعوني باش تشوفو الجديد 💛 | صورة: the kitten dancing happily in the rain | حركة: she dances and spins"
    )


def ad_template(studio: dict[str, Any], title: str) -> str:
    """A 3D product ad to start from: a Moroccan kaftan, a female voice-over in the channel's dialect, an end card.
    The brand, price and order line are placeholders: replace them with the real ones."""
    dialect = studio.get("channel", {}).get("dialect") or "مغربية"
    return (
        "النوع: إعلان\n"
        f"اللهجة: {dialect}\n"
        "الراوي: امرأة\n"
        "العلامة: دار القفطان\n"
        "السعر: 1490 درهم\n"
        "الطلب: اطلبيه دابا في الواتساب • التوصيل لجميع المدن\n"
        "المكان: a luxurious Moroccan riad at golden hour, carved white arches, zellige tiles, brass lanterns, rose petals\n"
        "الشخصية القفطان: elegant emerald green velvet Moroccan kaftan with fine gold sfifa embroidery down the front, "
        "gold aakad buttons, wide sleeves with gold trim, and a wide gold mdamma belt, displayed on an invisible mannequin\n"
        f"لقطة 1 [واسعة] الراوي: {title} | نص: {title} | صورة: the kaftan floating in the center of the riad courtyard, glowing rim light | حركة: slow orbit around the kaftan | مع: القفطان\n"
        "لقطة 2 [قريبة جدا] الراوي: تطريز يدوي بالصفيفة والعقاد | نص: صنعة يدوية | صورة: extreme close-up of the gold embroidery and buttons on the velvet | حركة: slow macro slide along the embroidery | مع: القفطان\n"
        "لقطة 3 [متوسطة] الراوي: مضمة ذهبية كتزيد الهيبة | نص: المضمة الذهبية | صورة: the gold belt catching the light, sparkles | حركة: light sweeps across the belt | مع: القفطان\n"
        "لقطة 4 [من تحت] الراوي: قفطان كيليق بالعرس والمناسبات | نص: لكل مناسبة | صورة: the kaftan from a low angle under a lit arch, rose petals falling | حركة: slow push in, petals falling | مع: القفطان\n"
        "لقطة 5 [واسعة] الراوي: اطلبيه دابا والتوصيل فابور | صورة: the kaftan in the courtyard with lanterns, space below for the price card | حركة: gentle pull back | مع: القفطان"
    )


def before_after_template(studio: dict[str, Any], title: str) -> str:
    """A before/after ad to start from: a silver and brass polish. Brand, price and order line are placeholders."""
    dialect = studio.get("channel", {}).get("dialect") or "مغربية"
    return (
        "النوع: قبل وبعد\n"
        f"اللهجة: {dialect}\n"
        "الراوي: امرأة\n"
        "العلامة: لمعة\n"
        "السعر: 79 درهم\n"
        "الطلب: اطلبيها دابا • الدفع عند الاستلام\n"
        "المكان: a bright Moroccan kitchen counter of white marble, soft morning light, zellige wall behind\n"
        "الشخصية البخاخ: sleek 500ml spray bottle of metal polish, translucent teal liquid, white trigger sprayer, "
        "gold label with a sparkle icon\n"
        "لقطة 1 [متوسطة] الراوي: البراد كحل وفقد اللمعة؟ شوفي الفرق | نص: قبل وبعد | قبل: a tarnished, dull, blackened Moroccan silver teapot on the counter, dark stains and fingerprints | صورة: the same teapot polished to a mirror shine, bright silver with sparkling highlights\n"
        f"لقطة 2 [متوسطة] الراوي: {title} كترجع الفضة والنحاس جداد | نص: {title} | صورة: the spray bottle standing on the marble counter, golden rim light | حركة: slow orbit around the bottle | مع: البخاخ\n"
        "لقطة 3 [قريبة] الراوي: بخة وحدة وتمسحي | نص: بخة وحدة | صورة: the bottle spraying a fine mist, droplets catching the light | حركة: mist sprays out in slow motion | مع: البخاخ\n"
        "لقطة 4 [من فوق] الراوي: حتى الصينية رجعات كتبرق | نص: النتيجة | قبل: a dull oxidized brass tray seen from above, green and brown stains | صورة: the same brass tray polished, gleaming warm gold with reflections\n"
        "لقطة 5 [متوسطة] الراوي: اطلبيها دابا والدفع عند الاستلام | صورة: the spray bottle next to the shining teapot, space below for the price card | حركة: gentle push in | مع: البخاخ"
    )
