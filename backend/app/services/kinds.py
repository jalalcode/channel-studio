"""Video templates ("kinds"): what sort of video this is.

A kind shapes three things:
- the script: its scene structure (the starter script, and what the writer agent is asked for);
- the shots: what the designer agent should favour, and how the automatic design behaves;
- the look: the accent colour and the background mood of the motion video.

To add a kind, add an entry to KINDS. Nothing else needs changing: the UI lists them from /api/meta.
"""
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


def get(kind: str | None) -> dict[str, Any]:
    return KINDS.get(kind or DEFAULT, KINDS[DEFAULT])


def valid(kind: str | None) -> str:
    return kind if kind in KINDS else DEFAULT


def public() -> list[dict[str, Any]]:
    """What the UI needs to show the choice."""
    return [{"id": k, "name": v["name"], "desc": v["desc"], "icon": v["icon"], "accent": v["theme"]["accent"]}
            for k, v in KINDS.items()]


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
        text = said.format(title=title, cta=cta, n=str(n_points or 3).translate(_AR_DIGITS))
        screen = section or " ".join(title.split()[:2])
        line = f"مشهد {i + 1} ({start}-{end}ث): {text}"
        lines.append(line if said == "{cta}" else f"{line} | على الشاشة: {screen}")
    return "\n".join(lines)
