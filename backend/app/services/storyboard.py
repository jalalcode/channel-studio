"""What the motion video shows: for each script scene, a section name and a few "beats".

A beat is one visual (title, icon, checklist…) that starts at a spoken word, so the picture
changes with the speech every few words, as in short-form motion videos.
Claude designs the beats when the API key is set; otherwise a simple automatic design is used.
Whatever comes back is sanitized here, so the template only ever sees valid data.
"""
import json
import logging
import re
from functools import lru_cache
from pathlib import Path

from app.services.script_parser import Scene

log = logging.getLogger(__name__)

TYPES = ("title", "icon", "checklist", "comment", "window", "waveform", "notes", "stat")
ICONS_FILE = Path(__file__).resolve().parent.parent / "motion" / "icons.json"
MAX_BEATS = 8
VERSION = "beats-2"  # part of the cache key: bump when the design format changes

_BEAT = {
    "type": "object",
    "properties": {
        "word": {"type": "integer"},
        "type": {"type": "string", "enum": list(TYPES)},
        "text": {"type": "string"},
        "accent": {"type": "string"},
        "icon": {"type": "string"},
        "label": {"type": "string"},
        "value": {"type": "string"},
        "items": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["word", "type", "text"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": {
        "scenes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"section": {"type": "string"}, "broll": {"type": "string"},
                               "beats": {"type": "array", "items": _BEAT}},
                "required": ["section", "broll", "beats"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["scenes"],
    "additionalProperties": False,
}

# Simple keyword -> icon guesses for the automatic design.
_KEYWORDS = {
    "صوت": "mic", "فيديو": "video", "صورة": "image", "صور": "image", "تصميم": "palette", "كود": "code",
    "برمجة": "code", "ذكاء": "sparkles", "روبوت": "bot", "هاتف": "smartphone", "جوال": "smartphone",
    "مال": "dollar-sign", "فلوس": "wallet", "ربح": "trending-up", "وقت": "clock", "ساعة": "clock",
    "دقيقة": "timer", "سرعة": "zap", "بحث": "search", "كتاب": "book-open", "تعلم": "graduation-cap",
    "موسيقى": "music", "أمان": "shield-check", "قفل": "lock", "رسالة": "message-circle", "إيميل": "mail",
    "بريد": "mail", "فكرة": "lightbulb", "هدف": "target", "نجاح": "trophy", "موقع": "globe", "إنترنت": "globe",
    "ملف": "file-text", "مونتاج": "scissors", "اجتماع": "users", "تقرير": "file-text", "كتابة": "pen-tool",
    "تابع": "bell", "اشترك": "bell", "أداة": "wand-sparkles", "أدوات": "wand-sparkles",
}
# Arabic keyword -> English stock-footage search, for the automatic design (Claude writes its own).
_BROLL = {
    "صوت": "microphone recording studio", "فيديو": "video editing", "صورة": "photographer camera",
    "تصميم": "graphic designer", "كود": "programming code screen", "برمجة": "programmer laptop",
    "ذكاء": "artificial intelligence technology", "روبوت": "robot", "هاتف": "smartphone hand",
    "جوال": "smartphone hand", "مال": "money cash", "فلوس": "money cash", "ربح": "stock market growth",
    "وقت": "clock time", "ساعة": "clock time", "سرعة": "fast city traffic", "بحث": "searching laptop",
    "كتاب": "reading book", "تعلم": "student studying", "موسيقى": "music headphones", "أمان": "cyber security",
    "رسالة": "texting phone", "بريد": "email laptop", "فكرة": "light bulb idea", "هدف": "target success",
    "نجاح": "celebration success", "موقع": "website browsing", "إنترنت": "internet network", "مونتاج": "video editing",
    "اجتماع": "business meeting", "كتابة": "writing notebook", "قناة": "youtube creator filming",
    "يوتيوب": "youtube creator filming", "طعام": "cooking food", "سفر": "travel airplane", "صحة": "healthy lifestyle",
    "رياضة": "workout gym", "قهوة": "coffee cup", "مدينة": "city aerial", "طبيعة": "nature landscape",
}
_FALLBACK_BROLL = ["abstract dark light", "city night aerial", "person using laptop", "technology abstract"]
_NUMBER = re.compile(r"(\d+|[٠-٩]+)\s*(%|٪)?")
_PUNCT = re.compile(r"[،,.؟?!:؛]$")


@lru_cache
def icons() -> dict[str, str]:
    return json.loads(ICONS_FILE.read_text(encoding="utf-8"))


def _s(v, limit: int) -> str:
    return re.sub(r"\s+", " ", v if isinstance(v, str) else "").strip()[:limit]


def _items(v, lo: int, hi: int, limit: int = 40) -> list[str]:
    out = [_s(x, limit) for x in v] if isinstance(v, list) else []
    out = [x for x in out if x][:hi]
    return out if len(out) >= lo else []


def sanitize(raw: dict | None, fallback_text: str) -> dict:
    """Any input -> one valid visual; falls back to a title."""
    raw = raw if isinstance(raw, dict) else {}
    kind = raw.get("type") if raw.get("type") in TYPES else "title"
    text = _s(raw.get("text"), 60) or fallback_text[:60]
    d = {"type": kind, "text": text}
    if kind == "title":
        accent = _s(raw.get("accent"), 30)
        d["accent"] = accent if accent and accent in text else ""
    elif kind == "icon":
        name = _s(raw.get("icon"), 40)
        d["icon"] = name if name in icons() else "sparkles"
    elif kind == "checklist":
        d["items"] = _items(raw.get("items"), 2, 6)
    elif kind == "comment":
        d["label"] = _s(raw.get("label"), 24) or "التعليقات"
    elif kind == "window":
        d["label"] = _s(raw.get("label"), 30) or text
        d["items"] = _items(raw.get("items"), 1, 4, 50)
    elif kind == "notes":
        d["items"] = _items(raw.get("items"), 2, 3, 30)
    elif kind == "stat":
        d["value"] = _s(raw.get("value"), 8)
    # a list type with too few items, or a stat with no number, reads badly: make it a title
    if (kind in ("checklist", "window", "notes") and not d.get("items")) or (kind == "stat" and not d.get("value")):
        return {"type": "title", "text": text, "accent": ""}
    return d


def sanitize_scene(raw: dict | None, scene: Scene) -> dict:
    """{section, beats: [{word, ...visual}]} with word indexes rising from 0 inside the narration."""
    raw = raw if isinstance(raw, dict) else {}
    n_words = max(1, len(scene.narration.split()))
    beats, last = [], -1
    for b in raw.get("beats", [])[:MAX_BEATS] if isinstance(raw.get("beats"), list) else []:
        if not isinstance(b, dict):
            continue
        w = b.get("word") if isinstance(b.get("word"), int) else last + 1
        w = 0 if not beats else min(max(w, last + 1), n_words - 1)
        if beats and w <= last:
            continue
        beats.append({"word": w, **sanitize(b, scene.onscreen)})
        last = w
    if not beats:
        beats = [{"word": 0, **sanitize(None, scene.onscreen)}]
    broll = re.sub(r"[^A-Za-z0-9 \-]", " ", _s(raw.get("broll"), 60))
    return {"section": _s(raw.get("section"), 24), "broll": " ".join(broll.split()), "beats": beats}


def guess_broll(text: str, index: int) -> str:
    """English footage search for a scene without one: a keyword match, else a generic background."""
    return next((v for kw, v in _BROLL.items() if kw in text), _FALLBACK_BROLL[index % len(_FALLBACK_BROLL)])


def _phrases(narration: str, size: int = 4) -> list[tuple[int, str]]:
    """(first word index, phrase): split at punctuation, then each clause into balanced chunks
    of about `size` words, so no word is left alone (5 words -> 3 + 2, not 4 + 1)."""
    words = narration.split()
    clauses, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        if _PUNCT.search(w) or i == len(words) - 1:
            clauses.append(cur)
            cur = []
    out = []
    for clause in clauses:
        n = -(-len(clause) // size)  # ceil
        for k in range(n):
            part = clause[round(k * len(clause) / n):round((k + 1) * len(clause) / n)]
            if part:
                out.append((part[0], " ".join(words[x] for x in part)))
    return out


def automatic(scenes: list[Scene], icons_on: bool = True, stats_on: bool = True) -> list[dict]:
    """Design without Claude: the spoken phrases as big titles, numbers as stats, keyword icons
    (the template can turn icons or stats off)."""
    out: list[dict] = []
    prev = ""
    for sc in scenes:
        beats = []
        phrases = _phrases(sc.narration) or [(0, sc.onscreen)]
        for w, phrase in phrases:
            clean = _PUNCT.sub("", phrase).strip() or phrase
            m = _NUMBER.search(clean) if stats_on else None
            icon = next((v for kw, v in _KEYWORDS.items() if kw in clean), None) if icons_on else None
            if m and prev != "stat":
                raw = {"type": "stat", "value": m.group(0).replace(" ", ""), "text": clean}
            elif icon and prev != "icon":
                raw = {"type": "icon", "icon": icon, "text": clean}
            else:
                parts = clean.split()
                raw = {"type": "title", "text": clean, "accent": max(parts, key=len) if len(parts) > 1 else ""}
            beats.append({"word": w, **raw})
            prev = raw["type"]
        out.append(sanitize_scene({"section": sc.onscreen.split()[0] if sc.onscreen else "",
                                   "broll": guess_broll(f"{sc.narration} {sc.onscreen}", len(out)), "beats": beats}, sc))
    return out


async def design(scenes: list[Scene], rules: str, use_ai: bool, kind: dict | None = None) -> tuple[list[dict], str]:
    """Returns (one {section, beats} per scene, "claude" | "auto")."""
    if use_ai:
        from app.core.responses import AppError
        from app.services import ai

        try:
            raw = await ai.storyboard(rules, [s.narration for s in scenes], sorted(icons()), SCHEMA, kind)
            if len(raw) >= len(scenes):
                return [sanitize_scene(r, s) for r, s in zip(raw, scenes)], "claude"
            log.warning("storyboard: %d designs for %d scenes, using automatic", len(raw), len(scenes))
        except AppError as exc:  # the video still renders with the automatic design
            log.warning("storyboard from Claude failed: %s", exc)
    auto = (kind or {}).get("auto", {})
    return automatic(scenes, auto.get("icons", True), auto.get("stats", True)), "auto"
