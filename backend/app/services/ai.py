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


async def storyboard(rules: str, narrations: list[str], icons: list[str], schema: dict,
                     kind: dict | None = None) -> list[dict]:
    """Claude splits each scene into beats (the app sanitizes whatever comes back)."""
    blocks = []
    for i, text in enumerate(narrations):
        numbered = " ".join(f"{k}:{w}" for k, w in enumerate(text.split()))
        blocks.append(f"مشهد {i + 1}: {numbered}")
    text = await _ask(
        "أنت مصمم موشن جرافيك لفيديوهات قصيرة عمودية (نصوص متحركة على خلفية داكنة، تتغير الصورة مع الكلام).\n"
        f"قواعد القناة:\n{rules}\n\n"
        "هذه مشاهد السكربت، وكل كلمة منطوقة مسبوقة برقمها داخل مشهدها:\n" + "\n".join(blocks) + "\n\n"
        "لكل مشهد أعد section (اسم قسم من كلمة أو كلمتين يتكرر للمشاهد المتتالية من نفس الفكرة، يظهر شارة أعلى الشاشة) "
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
