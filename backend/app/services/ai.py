"""Claude-powered marketer (ideas) and writer (scripts)."""
import json
import re

import anthropic

from app.core.config import get_settings
from app.core.responses import AppError


def _client() -> anthropic.AsyncAnthropic:
    s = get_settings()
    if not s.ai_on:
        raise AppError("ai_disabled", "Claude غير مفعّل. أضف ANTHROPIC_API_KEY في backend/.env", 503)
    return anthropic.AsyncAnthropic(api_key=s.anthropic_api_key or None)


async def _ask(prompt: str, max_tokens: int = 4000, schema: dict | None = None) -> str:
    s = get_settings()
    output_config: dict = {"effort": "low"}
    if schema:
        output_config["format"] = {"type": "json_schema", "schema": schema}
    try:
        msg = await _client().beta.messages.create(
            model=s.claude_model,
            max_tokens=max_tokens,
            output_config=output_config,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.AuthenticationError as exc:
        raise AppError("ai_auth", "مفتاح Claude غير صالح", 502) from exc
    except anthropic.RateLimitError as exc:
        raise AppError("ai_rate_limited", "كثير طلبات، جرّب بعد شوي", 429) from exc
    except anthropic.APIStatusError as exc:
        raise AppError("ai_error", "Claude ما قدر يرد الآن", 502) from exc
    except anthropic.APIConnectionError as exc:
        raise AppError("ai_offline", "تعذّر الاتصال بـ Claude", 502) from exc
    if msg.stop_reason == "refusal":
        raise AppError("ai_refused", "Claude رفض هذا الطلب، غيّر صياغة الفكرة", 422)
    return "".join(b.text for b in msg.content if b.type == "text").strip()


async def ideas(rules: str, existing: list[str], kind: dict | None = None) -> list[str]:
    form = f"كل الأفكار من نوع «{kind['name']}» ({kind['desc']}).\n" if kind else ""
    text = await _ask(
        "أنت وكيل المسوّق لقناة فيديوهات قصيرة.\n"
        f"قواعد القناة (CLAUDE.md):\n{rules}\n\n"
        f"اقترح 5 أفكار فيديو جديدة لا تكرر هذه العناوين: {' | '.join(existing)}.\n" + form +
        "كل فكرة عنوان قصير جذاب أقل من 70 حرفًا باللهجة المطلوبة. "
        "أعد مصفوفة JSON من النصوص فقط بدون أي شرح.",
        1500,
    )
    m = re.search(r"\[[\s\S]*\]", text)
    try:
        arr = json.loads(m.group(0)) if m else []
    except json.JSONDecodeError:
        arr = []
    out = [t.strip()[:120] for t in arr if isinstance(t, str) and t.strip()][:5]
    if not out:
        raise AppError("ai_empty", "ما قدرنا نجيب أفكار الآن", 502)
    return out


async def script(rules: str, title: str, seconds: int, kind: dict, fmt: str = "عمودي 9:16") -> str:
    text = await _ask(
        "أنت وكيل الكاتب لقناة فيديوهات قصيرة.\n"
        f"قواعد القناة (CLAUDE.md):\n{rules}\n\n"
        f"اكتب سكربت فيديو ({fmt}) مدته {seconds} ثانية عن: «{title}».\n"
        f"نوع الفيديو «{kind['name']}»: {kind['writer']}\n"
        "الصيغة: سطر لكل مشهد هكذا: مشهد N (من-إلىث): النص المنطوق | على الشاشة: كلمة أو كلمتان.\n"
        "ابدأ بخطاف قوي في أول ثانيتين واختم بجملة الختام. أعد السكربت فقط."
    )
    if not text:
        raise AppError("ai_empty", "ما قدر الكاتب يكمل الآن", 502)
    return text


DRAMA_FORMAT = """الأسلوب: <English: visual style, era, light>
المكان: <English: the main setting>
الشخصية <اسم>: <English: age, face, hair, beard, body, clothing, colours — precise and fixed> | صوت: <رجل كبير | رجل شاب | امرأة | طفل>
لقطة <N> [<واسعة|متوسطة|قريبة|قريبة جدا|من فوق|من تحت|من الخلف>] <اسم المتكلم أو الراوي>: <الجملة المنطوقة بالعربية> | EN: <English subtitle> | صورة: <English: what the frame shows> | حركة: <English: how people and camera move> | مع: <أسماء من في الصورة، مفصولة بفاصلة>"""


CARTOON_BRIEF = (
    "النوع كرتون: اكتب في أول السكربت «النوع: كرتون» و«اللهجة: {dialect}».\n"
    "- البطل حيوان لطيف (قطة، أرنب، كتكوت…) بملابس مميزة ثابتة (مثل معطف مطر أصفر وجزمة)، ووصفه بالإنجليزية دقيق "
    "(نوع الحيوان، لون الفرو، العينان، الملابس بألوانها). شخصية أو شخصيتان فقط.\n"
    "- الأسلوب: adorable 3D animated feature film still, cute fluffy animal, big expressive eyes, soft warm lighting.\n"
    "- الكلام بلهجة {dialect} العامية كما يتكلمها الناس، جمل قصيرة مضحكة أو لطيفة، ويجوز إيموجي واحد في آخر الجملة.\n"
    "- لا حاجة للترجمة الإنجليزية (اترك EN)، ولا للراوي إلا نادرًا. صوت الحيوان الصغير: «صوت: قطة صغيرة» أو «طفل».\n"
    "- الصور والحركة لطيفة ومرحة (يرقص، يقفز في بركة ماء، يلوّح بيده…)، وكل لقطة 2 إلى 4 ثوانٍ.\n"
)


AD_BRIEF = (
    "النوع إعلان: اكتب في أول السكربت «النوع: إعلان» و«اللهجة: {dialect}» و«الراوي: امرأة» أو «رجل» حسب المنتج، "
    "ثم «العلامة:» و«السعر:» و«الطلب:» (اترك ما لا تعرفه مكتوبًا بين أقواس ليملأه صاحب المنتج، ولا تخترع سعرًا).\n"
    "- المنتج «شخصية» واحدة بوصف إنجليزي دقيق وثابت (المادة، اللون، النقوش، الأجزاء) ويظهر في كل لقطة («مع:»).\n"
    "- الأسلوب: premium 3D product commercial render، إضاءة استوديو فاخرة، والمكان يليق بالمنتج.\n"
    "- كل الكلام بصوت الراوي فقط، بلهجة {dialect}، جمل قصيرة جذابة (3 إلى 9 كلمات)، 5 إلى 8 لقطات.\n"
    "- لكل لقطة «نص:» عنوان قصير جدًا (1 إلى 3 كلمات) يظهر كبيرًا على الشاشة، إلا اللقطة الأخيرة فهي للدعوة للطلب.\n"
    "- الصور: لقطة بطولية، تفاصيل قريبة جدًا للصنعة، المنتج في الاستعمال أو المكان، ثم لقطة ختام بمساحة للسعر.\n"
    "- الحركة: دوران بطيء حول المنتج، انزلاق ماكرو، ضوء يمرّ على السطح. لا تذكر منافسين ولا وعودًا غير صحيحة.\n"
)


BEFORE_AFTER_BRIEF = (
    "النوع قبل وبعد: نفس قواعد الإعلان، لكن اكتب «النوع: قبل وبعد». لقطتان أو ثلاث لقطات مقارنة: فيها «| قبل: …» "
    "(بالإنجليزية: الشيء قبل المنتج، المشكلة واضحة) و«صورة:» (نفس الشيء ونفس الكادر بعد المنتج، التغيير وحده)، "
    "وبلا «مع:» ولا «حركة:». ابدأ بلقطة مقارنة تشد من أول ثانية، ثم المنتج، ثم طريقة الاستعمال، ثم مقارنة ثانية، ثم الطلب. "
    "اجعل النتيجة صادقة ومعقولة، ولا تعد بما لا يفعله المنتج.\n"
)


async def drama_script(rules: str, title: str, seconds: int, genre: str = "history", dialect: str = "") -> str:
    """A short drama: characters with fixed looks, shots with dialogue, image and motion prompts.
    genre "cartoon": a cute 3D animal speaking the channel's dialect."""
    if genre in ("ad", "beforeafter"):
        text = await _ask(
            "أنت مخرج إعلانات قصيرة عمودية بصور ثلاثية الأبعاد تُولَّد بالذكاء الاصطناعي.\n"
            f"قواعد القناة (CLAUDE.md):\n{rules}\n\n"
            f"اكتب إعلانًا مدته نحو {min(seconds, 30)} ثانية عن: «{title}».\n"
            f"الصيغة بالضبط، سطر لكل عنصر (وأضف «| نص: …» للقطة):\n{DRAMA_FORMAT}\n\n"
            + AD_BRIEF.format(dialect=dialect or "القناة")
            + (BEFORE_AFTER_BRIEF if genre == "beforeafter" else "") +
            "أعد السكربت فقط بلا شرح ولا ترقيم إضافي ولا Markdown.",
            4000,
        )
        if not text:
            raise AppError("ai_empty", "ما قدر الكاتب يكمل الآن", 502)
        return text.replace("```", "").strip()
    cartoon = genre == "cartoon"
    intro = ("أنت كاتب ومخرج فيديوهات كرتون قصيرة عمودية لحيوانات لطيفة تتكلم، تُولَّد صورها وحركتها بالذكاء الاصطناعي.\n"
             if cartoon else
             "أنت كاتب ومخرج دراما تاريخية قصيرة لفيديوهات عمودية تُولَّد صورها وحركتها بالذكاء الاصطناعي.\n")
    brief = CARTOON_BRIEF.format(dialect=dialect or "القناة") if cartoon else ""
    text = await _ask(
        intro +
        f"قواعد القناة (CLAUDE.md):\n{rules}\n\n"
        f"اكتب {'فيديو' if cartoon else 'دراما'} مدته نحو {seconds} ثانية عن: «{title}».\n"
        f"الصيغة بالضبط، سطر لكل عنصر:\n{DRAMA_FORMAT}\n\n" + brief +
        "قواعد:\n"
        "- 8 إلى 14 لقطة، كل لقطة جملة واحدة قصيرة (3 إلى 12 كلمة) تُنطق في نحو 2 إلى 5 ثوانٍ.\n"
        "- اعتمد على الحوار بين الشخصيات، والراوي للتمهيد والانتقال والخاتمة فقط. ابدأ بلقطة تشد من أول ثانيتين.\n"
        "- 2 إلى 4 شخصيات، ووصف كل شخصية بالإنجليزية دقيق وثابت (عمر، وجه، شعر، لحية، لباس بألوانه) لأنه يُستعمل لكل الصور.\n"
        "- صورة وحركة بالإنجليزية، ملموسة وقابلة للتصوير، بلا نص مكتوب في الصورة، وبلا دماء أو عنف صريح.\n"
        "- مع: من يظهر في الصورة من الشخصيات المعرّفة (المتكلم عادة). لقطات الراوي قد تكون بلا شخصيات.\n"
        "- لا تُظهر الأنبياء ولا الصحابة ولا آل البيت ولا الملائكة بصورة أو صوت أو حوار. إن كانت القصة عنهم فاروِ "
        "أفعالهم وأقوالهم بصوت الراوي، واجعل الصور لأماكن وأشياء وأشخاص آخرين.\n"
        "- التزم بالروايات التاريخية المعروفة، ولا تنسب لشخصية حقيقية قولًا مختلقًا على أنه ثابت؛ الحوار الدرامي يكون بالمعنى.\n"
        "أعد السكربت فقط بلا شرح ولا ترقيم إضافي ولا Markdown.",
        6000,
    )
    if not text:
        raise AppError("ai_empty", "ما قدر الكاتب يكمل الآن", 502)
    return text.replace("```", "").strip()


async def race_data(rules: str, title: str) -> str:
    """A first draft of the data for a bar chart race. The user must check it against the source."""
    text = await _ask(
        "أنت محرر بيانات لقناة فيديوهات «سباق الأعمدة» (bar chart race).\n"
        f"قواعد القناة (CLAUDE.md):\n{rules}\n\n"
        f"جهّز بيانات فيديو عن: «{title}».\n"
        "الصيغة بالضبط:\n"
        "العنوان: <عنوان قصير جذاب>\nالوصف: <ما الذي تقيسه الأرقام>\nالوحدة: <وحدة القياس>\n"
        "المصدر: <اسم الجهة الناشرة للأرقام وسنة النشر>\nالأعمدة: <10 إلى 15>\n"
        "الختام: <3 جمل قصيرة تدعو للتفاعل مفصولة بـ |>\nالبيانات:\n"
        "الاسم,<سنة>,<سنة>,...\n<اسم العنصر>,<رقم>,<رقم>,...\n\n"
        "قواعد: 12 إلى 20 عنصرًا، و6 إلى 20 فترة متتالية. الأرقام بلا فواصل ولا وحدات. أسماء الدول بالعربية المعروفة. "
        "استعمل فقط أرقامًا منشورة تعرفها من مصدر موثوق (البنك الدولي، الأمم المتحدة، Our World in Data…)، واذكر المصدر. "
        "إن لم تعرف رقمًا فاترك خانته فارغة ولا تخترعه. أعد النص فقط بلا شرح ولا Markdown.",
        6000,
    )
    if not text:
        raise AppError("ai_empty", "ما قدر المحرر يكمل الآن", 502)
    return text.replace("```", "").strip()


async def storyboard(rules: str, narrations: list[str], icons: list[str], schema: dict,
                     kind: dict | None = None) -> list[dict]:
    """Claude splits each scene into beats (the app sanitizes whatever comes back)."""
    blocks = []
    for i, text in enumerate(narrations):
        numbered = " ".join(f"{k}:{w}" for k, w in enumerate(text.split()))
        blocks.append(f"مشهد {i + 1}: {numbered}")
    text = await _ask(
        "أنت مصمم موشن جرافيك لفيديوهات قصيرة عمودية (نصوص متحركة فوق لقطات فيديو حقيقية، تتغير الصورة مع الكلام).\n"
        f"قواعد القناة:\n{rules}\n\n"
        "هذه مشاهد السكربت، وكل كلمة منطوقة مسبوقة برقمها داخل مشهدها:\n" + "\n".join(blocks) + "\n\n"
        "لكل مشهد أعد broll: عبارة بحث إنجليزية من 2 إلى 4 كلمات لمقطع فيديو حقيقي (stock footage) يظهر خلف المشهد، "
        "تصف شيئًا يمكن تصويره (أشخاص، أماكن، أشياء، أفعال) مثل \"woman typing laptop\" أو \"city traffic night\"، "
        "لا مفاهيم مجردة ولا أسماء علامات تجارية، ولا تكررها بين المشاهد.\n"
        "و section (اسم قسم من كلمة أو كلمتين يتكرر للمشاهد المتتالية من نفس الفكرة، يظهر شارة أعلى الشاشة) "
        "و beats: لقطات تتبدل مع الكلام، لقطة كل 3 إلى 6 كلمات تقريبًا. "
        "word = رقم الكلمة التي تبدأ عندها اللقطة (الأولى دائمًا 0، والأرقام تصاعدية).\n"
        "أنواع اللقطة:\n"
        "- title: العبارة المنطوقة مختصرة بخط كبير (text) وكلمة منها تُلوّن (accent).\n"
        "- icon: بلاطة تطبيق بأيقونة (icon من القائمة) وعنوان تحتها (text).\n"
        "- checklist: عنوان (text) و3 إلى 6 عناصر قصيرة (items) تُعلَّم واحدًا واحدًا.\n"
        "- comment: صندوق تعليق: عنوان صغير (label) ونص يُكتب حرفًا حرفًا (text).\n"
        "- window: نافذة برنامج: اسمها (label) و2 إلى 4 أسطر (items).\n"
        "- waveform: موجة صوت متحركة وجملة تحتها (text).\n"
        "- notes: 2 أو 3 ملاحظات قصيرة مائلة (items) وعنوان (text).\n"
        "- stat: رقم بارز (value مثل 3 أو 90%) ووصف قصير (text).\n"
        f"أسماء الأيقونات المسموحة: {', '.join(icons)}.\n"
        "اجعل title هو الغالب، ونوّع بالبقية حين يناسب المعنى (قائمة لما يُعدّد، رقم لما فيه رقم، أيقونة لأداة أو شيء). "
        "لا تكرر نفس النوع غير title في لقطتين متتاليتين. النصوص قصيرة جدًا (أقل من 6 كلمات) وبنفس لهجة السكربت. "
        + (f"نوع الفيديو «{kind['name']}»: {kind['designer']}\n" if kind else "")
        + "أعد JSON فقط.",
        8000,
        schema,
    )
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AppError("ai_empty", "ما قدر المصمم يكمل الآن", 502) from exc
    return data.get("scenes", []) if isinstance(data, dict) else []
