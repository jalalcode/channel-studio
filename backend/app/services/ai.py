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


async def _ask(prompt: str, max_tokens: int = 4000) -> str:
    s = get_settings()
    try:
        msg = await _client().beta.messages.create(
            model=s.claude_model,
            max_tokens=max_tokens,
            output_config={"effort": "low"},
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


async def ideas(rules: str, existing: list[str]) -> list[str]:
    text = await _ask(
        "أنت وكيل المسوّق لقناة فيديوهات قصيرة.\n"
        f"قواعد القناة (CLAUDE.md):\n{rules}\n\n"
        f"اقترح 5 أفكار فيديو جديدة لا تكرر هذه العناوين: {' | '.join(existing)}.\n"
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


async def script(rules: str, title: str, seconds: int) -> str:
    text = await _ask(
        "أنت وكيل الكاتب لقناة فيديوهات قصيرة.\n"
        f"قواعد القناة (CLAUDE.md):\n{rules}\n\n"
        f"اكتب سكربت فيديو عمودي مدته {seconds} ثانية عن: «{title}».\n"
        "الصيغة: سطر لكل مشهد هكذا: مشهد N (من-إلىث): النص المنطوق | على الشاشة: كلمة أو كلمتان.\n"
        "ابدأ بخطاف قوي في أول ثانيتين واختم بجملة الختام. أعد السكربت فقط."
    )
    if not text:
        raise AppError("ai_empty", "ما قدر الكاتب يكمل الآن", 502)
    return text
