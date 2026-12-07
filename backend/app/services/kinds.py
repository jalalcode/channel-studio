"""Video templates ("kinds"): what sort of video this is.

A kind shapes three things:
- the script: its scene structure (the starter script, and what the writer agent is asked for);
- the shots: what the designer agent should favour, and how the automatic design behaves;
- the look: the accent colour and the background mood of the motion video.

Built-in kinds are in KINDS. The user's own kinds are made on the channel page and stored with the
channel settings (Setting "kinds"); `sanitize_custom` cleans what the UI sends, `all_kinds` merges both.
The UI lists them all from /api/meta.
"""
import re
import secrets
from typing import Any

DEFAULT = "explainer"
_AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

# scene: (on-screen word, empty = the title's first words; what is said there; share of the video's length)
KINDS: dict[str, dict[str, Any]] = {
    "explainer": {
        "name": "شرح",
        "desc": "مشكلة ثم حل خطوة بخطوة ثم نتيجة",
        "icon": "lightbulb",
        "scenes": [
            ("", "{title}؟ خلني أوريك", 0.06),
            ("المشكلة", "المشكلة اللي يواجهها الكل…", 0.29),
            ("الحل", "الحل خطوة بخطوة…", 0.4),
            ("النتيجة", "النتيجة…", 0.18),
            ("", "{cta}", 0.07),
        ],
        "writer": "فيديو شرح: خطاف، ثم المشكلة، ثم الحل خطوة بخطوة (مشهد لكل خطوة)، ثم النتيجة، ثم الختام.",
        "designer": "فضّل window لخطوات العمل داخل برنامج، وicon للأدوات، وchecklist لما يُعدّد.",
        "auto": {"icons": True, "stats": True},
        "theme": {"accent": "#E8744F", "bg-1": "#1d1715", "bg-2": "#0e0c0b", "bg-3": "#090807", "paper": "#f3ede4"},
    },
    "tips": {
        "name": "نصائح",
        "desc": "قائمة مرقّمة: كل نصيحة في مشهد",
        "icon": "list-checks",
        "scenes": [
            ("", "{n} أشياء عن {title}، والأخيرة أهمها", 0.08),
            ("١", "أولًا…", 0.22),
            ("٢", "ثانيًا…", 0.22),
            ("٣", "ثالثًا، وهي الأهم…", 0.26),
            ("الخلاصة", "احفظها: … و… و…", 0.14),
            ("", "{cta}", 0.08),
        ],
        "writer": "فيديو نصائح مرقّمة: خطاف يذكر عدد النصائح، ثم مشهد لكل نصيحة يبدأ برقمها (أولًا، ثانيًا…)، "
                  "ثم خلاصة سريعة تعيدها، ثم الختام. على الشاشة: رقم النصيحة وكلمتها.",
        "designer": "اجعل section لكل نصيحة رقمها (١، ٢، ٣). فضّل checklist في الخلاصة، وstat للأرقام، وicon للأدوات.",
        "auto": {"icons": True, "stats": True},
        "theme": {"accent": "#2EC4A6", "bg-1": "#0f1d1a", "bg-2": "#0a1210", "bg-3": "#060b0a", "paper": "#eaf4f0"},
    },
    "story": {
        "name": "قصة",
        "desc": "بداية ثم عقدة ثم تحوّل ثم الدرس",
        "icon": "book-open",
        "scenes": [
            ("", "ما توقعت أبدًا إن {title}…", 0.08),
            ("البداية", "كان كل شيء عادي…", 0.24),
            ("العقدة", "وفجأة…", 0.26),
            ("التحوّل", "وهنا تغيّر كل شيء…", 0.22),
            ("الدرس", "اللي تعلمته…", 0.13),
            ("", "{cta}", 0.07),
        ],
        "writer": "فيديو قصة بصيغة الحكي: خطاف يشوّق للنهاية، ثم البداية، ثم العقدة، ثم لحظة التحوّل، ثم الدرس "
                  "في جملة واحدة، ثم الختام. جمل قصيرة وإيقاع سريع.",
        "designer": "القصة تُحكى بالكلام: اجعل title الغالب بكلمة ملوّنة قوية، وnotes للحظة التحوّل، وcomment لجملة قيلت. "
                    "قلّل window وchecklist.",
        "auto": {"icons": False, "stats": True},
        "theme": {"accent": "#B48CFF", "bg-1": "#1a1422", "bg-2": "#0f0c15", "bg-3": "#09070d", "paper": "#f1ecf7"},
    },
    "compare": {
        "name": "مقارنة",
        "desc": "هذا ضد ذاك: معايير ثم حكم",
        "icon": "scale",
        "scenes": [
            ("", "{title}: أيهما أفضل فعلًا؟", 0.08),
            ("الأول", "الأول ممتاز في…", 0.22),
            ("الثاني", "أما الثاني فيتفوق في…", 0.22),
            ("الفرق", "الفرق الحقيقي…", 0.22),
            ("الحكم", "إذا كنت… اختر الأول، وإذا… اختر الثاني", 0.18),
            ("", "{cta}", 0.08),
        ],
        "writer": "فيديو مقارنة بين خيارين: خطاف بسؤال أيهما أفضل، ثم نقاط قوة الأول، ثم الثاني، ثم الفرق الحاسم "
                  "(بأرقام إن وجدت)، ثم حكم واضح حسب حاجة المشاهد، ثم الختام.",
        "designer": "اجعل section اسم الخيار المتكلم عنه. فضّل stat للأرقام، وchecklist للمزايا، وnotes للحكم، وicon لكل خيار.",
        "auto": {"icons": True, "stats": True},
        "theme": {"accent": "#4FA3FF", "bg-1": "#111a26", "bg-2": "#0a0f17", "bg-3": "#06090e", "paper": "#ebf1f8"},
    },
    "news": {
        "name": "خبر",
        "desc": "ماذا حدث، لماذا يهمك، وماذا بعد",
        "icon": "newspaper",
        "scenes": [
            ("عاجل", "خبر اليوم: {title}", 0.1),
            ("ماذا حدث", "اللي صار باختصار…", 0.3),
            ("لماذا يهمك", "ليش هذا يهمك…", 0.3),
            ("ماذا بعد", "المتوقع بعدين…", 0.22),
            ("", "{cta}", 0.08),
        ],
        "writer": "فيديو خبر سريع: العنوان في الخطاف، ثم ماذا حدث بالأرقام والتواريخ، ثم لماذا يهم المشاهد، "
                  "ثم ماذا بعد، ثم الختام. لا تبالغ ولا تضف معلومات غير مؤكدة.",
        "designer": "فضّل stat للأرقام والتواريخ، وwindow لما يشبه منشورًا أو إعلانًا رسميًا، وicon للجهة أو المنتج.",
        "auto": {"icons": True, "stats": True},
        "theme": {"accent": "#FF4D5E", "bg-1": "#1f1214", "bg-2": "#120b0c", "bg-3": "#0b0708", "paper": "#f7ecec"},
    },
    "quote": {
        "name": "اقتباس وتحفيز",
        "desc": "جملة قوية، معناها، ثم تطبيقها",
        "icon": "quote",
        "scenes": [
            ("", "«…»", 0.2),
            ("المعنى", "يعني…", 0.32),
            ("طبّقها", "جرّب اليوم…", 0.36),
            ("", "{cta}", 0.12),
        ],
        "writer": "فيديو اقتباس أو تحفيز: يبدأ بالجملة نفسها (اذكر قائلها إن كان معروفًا ومؤكدًا)، ثم معناها ببساطة، "
                  "ثم خطوة عملية يطبقها المشاهد اليوم، ثم الختام. نبرة هادئة وجمل قليلة.",
        "designer": "إيقاع هادئ: لقطات أقل وأطول (كل 5 إلى 8 كلمات). title الغالب بكلمة ملوّنة واحدة، وnotes للتطبيق. "
                    "بلا window ولا icon غالبًا.",
        "auto": {"icons": False, "stats": False},
        "theme": {"accent": "#E8B54F", "bg-1": "#1d1a12", "bg-2": "#110f0a", "bg-3": "#0a0906", "paper": "#f6f1e4"},
    },
}


# ---------- the user's own kinds ----------
MAX_CUSTOM = 30
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_ID = re.compile(r"^c_[a-z0-9]{1,12}$")
_BASE_DARK = (20, 16, 14)
_BASE_PAPER = (245, 240, 234)


def _txt(v: Any, limit: int) -> str:
    return re.sub(r"[ \t]+", " ", v if isinstance(v, str) else "").strip()[:limit]


def _mix(hex_color: str, base: tuple[int, int, int], amount: float, darken: float = 1.0) -> str:
    c = [int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]
    out = [round((b + (x - b) * amount) * darken) for x, b in zip(c, base)]
    return "#" + "".join(f"{max(0, min(255, v)):02x}" for v in out)


def theme_from_accent(accent: str) -> dict[str, str]:
    """Background mood and paper colour tinted by the accent, like the built-in kinds."""
    return {"accent": accent, "bg-1": _mix(accent, _BASE_DARK, 0.1), "bg-2": _mix(accent, _BASE_DARK, 0.05, 0.62),
            "bg-3": _mix(accent, _BASE_DARK, 0.03, 0.4), "paper": _mix(accent, _BASE_PAPER, 0.06)}


def sanitize_custom(raw: Any) -> list[dict[str, Any]]:
    """Whatever the UI sends -> a list of valid custom kinds (bad entries are dropped)."""
    from app.services import storyboard

    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for k in raw if isinstance(raw, list) else []:
        if not isinstance(k, dict) or not _txt(k.get("name"), 24):
            continue
        kid = k.get("id") if isinstance(k.get("id"), str) and _ID.match(k["id"]) else ""
        while not kid or kid in seen:
            kid = "c_" + secrets.token_hex(4)
        scenes = []
        for sc in k.get("scenes") if isinstance(k.get("scenes"), list) else []:
            if not isinstance(sc, dict):
                continue
            said = _txt(sc.get("said"), 140)
            if not said:
                continue
            try:
                share = max(1.0, min(100.0, float(sc.get("share") or 10)))
            except (TypeError, ValueError):
                share = 10.0
            scenes.append({"screen": _txt(sc.get("screen"), 24), "said": said, "share": share})
        if len(scenes) < 2:
            continue
        auto = k.get("auto") if isinstance(k.get("auto"), dict) else {}
        accent = k.get("accent") if isinstance(k.get("accent"), str) and _HEX.match(k["accent"]) else "#E8744F"
        icon = k.get("icon") if k.get("icon") in storyboard.icons() else "sparkles"
        seen.add(kid)
        out.append({
            "id": kid, "name": _txt(k.get("name"), 24), "desc": _txt(k.get("desc"), 60), "icon": icon,
            "scenes": scenes[:10], "writer": _txt(k.get("writer"), 800), "designer": _txt(k.get("designer"), 600),
            "auto": {"icons": auto.get("icons") is not False, "stats": auto.get("stats") is not False},
            "accent": accent.upper(),
        })
        if len(out) >= MAX_CUSTOM:
            break
    return out


EXPORT_TYPE = "channel-studio/video-templates"


def export_file(custom: list[dict[str, Any]], ids: list[str] | None = None) -> dict[str, Any]:
    """The shareable file: the chosen kinds without their local ids."""
    chosen = [c for c in custom if not ids or c["id"] in ids]
    return {"type": EXPORT_TYPE, "version": 1,
            "kinds": [{k: v for k, v in c.items() if k != "id"} for c in chosen]}


def merge_import(custom: list[dict[str, Any]], payload: Any) -> tuple[list[dict[str, Any]], list[str], int]:
    """Add the kinds of an exported file (or a bare list / single kind) to the user's own.

    Imported kinds always get new ids; a name already taken gets a number. Returns
    (new custom list, names added, entries skipped).
    """
    if isinstance(payload, dict) and isinstance(payload.get("kinds"), list):
        raw = payload["kinds"]
    elif isinstance(payload, list):
        raw = payload
    elif isinstance(payload, dict) and "scenes" in payload:
        raw = [payload]
    else:
        raw = []
    entries = [{k: v for k, v in e.items() if k != "id"} if isinstance(e, dict) else e for e in raw]
    clean = sanitize_custom(entries)
    names = {c["name"] for c in custom}
    room = max(0, MAX_CUSTOM - len(custom))
    added: list[dict[str, Any]] = []
    for c in clean[:room]:
        name, n = c["name"], 2
        while name in names:
            suffix = f" ({n})"
            name, n = c["name"][: 24 - len(suffix)] + suffix, n + 1
        names.add(name)
        added.append({**c, "name": name})
    merged = sanitize_custom(custom + added)  # also guarantees unique ids
    return merged, [c["name"] for c in added], len(raw) - len(added)


def _custom() -> list[dict[str, Any]]:
    from sqlmodel import Session

    from app.core.db import engine
    from app.models import Setting

    with Session(engine) as s:
        row = s.get(Setting, "kinds")
        return row.value if row and isinstance(row.value, list) else []


def _as_kind(c: dict[str, Any]) -> dict[str, Any]:
    """A stored custom kind in the same shape as the built-in ones."""
    return {
        "name": c["name"], "desc": c["desc"], "icon": c["icon"], "custom": True,
        "scenes": [(sc["screen"], sc["said"], sc["share"]) for sc in c["scenes"]],
        "writer": c["writer"] or "التزم بهيكل المشاهد: " + "، ثم ".join(
            f"{sc['screen'] or 'مشهد'} ({sc['said']})" for sc in c["scenes"]) + ".",
        "designer": c["designer"], "auto": c["auto"], "theme": theme_from_accent(c["accent"]),
    }


def all_kinds() -> dict[str, dict[str, Any]]:
    return {**KINDS, **{c["id"]: _as_kind(c) for c in _custom()}}


def get(kind: str | None) -> dict[str, Any]:
    if kind in KINDS:
        return KINDS[kind]
    return all_kinds().get(kind or DEFAULT, KINDS[DEFAULT])


def valid(kind: str | None) -> str:
    """A known kind id; a deleted custom kind falls back to the default."""
    return kind if kind in KINDS or (kind and kind in all_kinds()) else DEFAULT


def public() -> list[dict[str, Any]]:
    """What the UI needs to show the choice (built-in first, then the user's own)."""
    from app.services import storyboard

    icons = storyboard.icons()
    return [{"id": k, "name": v["name"], "desc": v["desc"], "icon": v["icon"], "icon_svg": icons.get(v["icon"], ""),
             "accent": v["theme"]["accent"], "custom": bool(v.get("custom"))}
            for k, v in all_kinds().items()]


def builtin_as_custom(kind: str) -> dict[str, Any]:
    """A built-in kind in the editable shape, to start a custom one from."""
    k = KINDS[kind]
    return {"name": k["name"], "desc": k["desc"], "icon": k["icon"], "writer": k["writer"], "designer": k["designer"],
            "auto": dict(k["auto"]), "accent": k["theme"]["accent"],
            "scenes": [{"screen": a, "said": b, "share": round(c * 100)} for a, b, c in k["scenes"]]}


def theme(kind: str | None, accent_override: str = "") -> dict[str, str]:
    t = dict(get(kind)["theme"])
    if accent_override:
        t["accent"] = accent_override
    return t


def starter_script(kind: str | None, title: str, seconds: int, cta: str) -> str:
    """A fill-in-the-blanks script with this kind's structure and timings."""
    scenes = get(kind)["scenes"]
    n_points = sum(1 for s, _, _ in scenes if s in ("١", "٢", "٣"))
    lines, t = [], 0.0
    total = sum(share for _, _, share in scenes)
    for i, (section, said, share) in enumerate(scenes):
        start = round(t)
        t += seconds * share / total
        end = seconds if i == len(scenes) - 1 else max(round(t), start + 1)
        n = str(n_points or 3).translate(_AR_DIGITS)
        text = said.replace("{title}", title).replace("{cta}", cta).replace("{n}", n)
        screen = section or " ".join(title.split()[:2])
        line = f"مشهد {i + 1} ({start}-{end}ث): {text}"
        lines.append(line if said == "{cta}" else f"{line} | على الشاشة: {screen}")
    return "\n".join(lines)
