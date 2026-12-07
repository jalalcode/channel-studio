"""Channel settings, agents, cost and connections, plus first-run sample data."""
from copy import deepcopy
from typing import Any

from sqlmodel import Session, select

from app.models import Setting, Video

DEFAULTS: dict[str, Any] = {
    "channel": {
        "name": "قناتي التقنية",
        "niche": "أدوات الذكاء الاصطناعي للمبتدئين",
        "dialect": "سعودية 100٪",
        "audience": "25–40 سنة",
        "tone": "خفيفة، مباشرة، فيها حماس",
        "len": 45,
        "cta": "تابع عشان ما يفوتك الجزء الجاي",
        "forbid": "نصائح عامة\nمصطلحات إنجليزية بدون شرح\nوعود أرباح",
    },
    "agents": [
        {"k": "marketer", "n": "المسوّق", "i": "bulb", "r": "يقترح أفكارًا من ترند المنصات وأسئلة الجمهور، ويقيس أي الفيديوهات نجحت ليقترح مثلها."},
        {"k": "writer", "n": "الكاتب", "i": "pen", "r": "يكتب سكربت قصيرًا يبدأ بخطاف في أول ثانيتين، جملة لكل مشهد، باللهجة المحددة في CLAUDE.md."},
        {"k": "designer", "n": "المصمم", "i": "brush", "r": "يحوّل السكربت إلى مشاهد عمودية 1080x1920 بكلمة مفتاحية على الشاشة وحركة خفيفة."},
        {"k": "publisher", "n": "الناشر", "i": "send", "r": "يكتب العنوان والوصف والهاشتاقات، ويجدول الفيديو عبر Metricool على TikTok ويوتيوب."},
    ],
    "cost": {"c": 0, "v": 1, "n": 16},
    "conn": {"Metricool": True, "vidIQ": True, "TikTok": True, "YouTube": False},
    "kinds": [],  # the user's own video templates (see app/services/kinds.py)
}

SAMPLE_VIDEOS = [
    {"title": "٣ أدوات ذكاء اصطناعي تختصر عليك ساعة كل يوم", "stage": 4, "checks": [True, True, True], "plat": ["TikTok", "YouTube Shorts"],
     "script": "مشهد 1 (0-2ث): عندك ساعة ضايعة كل يوم؟ | على الشاشة: ساعة؟\nمشهد 2 (2-15ث): الأداة الأولى تلخّص لك أي اجتماع في دقيقة | على الشاشة: تلخيص\nمشهد 3 (15-30ث): الثانية ترتّب إيميلاتك حسب الأهم | على الشاشة: إيميل\nمشهد 4 (30-42ث): والثالثة تكتب لك أول مسودة لأي تقرير | على الشاشة: مسودة\nمشهد 5 (42-45ث): تابع عشان ما يفوتك الجزء الجاي"},
    {"title": "وش الفرق بين Claude وChatGPT في الكتابة؟", "stage": 3, "checks": [True, True, True],
     "script": "مشهد 1 (0-2ث): كلهم يكتبون… بس مو بنفس الطريقة | على الشاشة: الفرق؟\nمشهد 2 (2-20ث): جربت نفس الطلب على الاثنين، وهذي النتيجة | على الشاشة: نفس الطلب\nمشهد 3 (20-40ث): الأول أطول وأرتب، الثاني أسرع وأقصر | على الشاشة: أطول / أسرع\nمشهد 4 (40-45ث): تابع عشان ما يفوتك الجزء الجاي"},
    {"title": "خليت الذكاء الاصطناعي يخطط لي أسبوع كامل", "stage": 2,
     "script": "مشهد 1 (0-2ث): سلّمت أسبوعي كامل للذكاء الاصطناعي | على الشاشة: أسبوع كامل\nمشهد 2 (2-25ث): أعطيته مواعيدي وأهدافي، ورتّب لي كل يوم | على الشاشة: جدول\nمشهد 3 (25-42ث): يوم الأربعاء خرب كل شي، وهنا المفاجأة | على الشاشة: الأربعاء\nمشهد 4 (42-45ث): تابع عشان ما يفوتك الجزء الجاي"},
    {"title": "أسهل طريقة تسوي فيها عرض تقديمي في ٥ دقايق", "stage": 1,
     "script": "مشهد 1 (0-2ث): عرض تقديمي كامل… في خمس دقايق؟ | على الشاشة: ٥ دقايق"},
    {"title": "غلطة يسويها الكل لما يكتب طلب للذكاء الاصطناعي", "stage": 0},
]


def seed(session: Session) -> None:
    """Insert defaults and sample videos the first time the app starts."""
    if session.get(Setting, "channel") is not None:
        return
    for key, value in DEFAULTS.items():
        session.add(Setting(key=key, value=deepcopy(value)))
    from datetime import datetime, timedelta, timezone

    base = datetime.now(timezone.utc)
    for i, v in enumerate(SAMPLE_VIDEOS):
        session.add(Video(created_at=base - timedelta(minutes=i), **v))
    session.commit()


def get_studio(session: Session) -> dict[str, Any]:
    rows = {s.key: s.value for s in session.exec(select(Setting)).all()}
    return {k: rows.get(k, deepcopy(DEFAULTS[k])) for k in DEFAULTS}


def patch_studio(session: Session, patch: dict[str, Any]) -> dict[str, Any]:
    for key, value in patch.items():
        if value is None or key not in DEFAULTS:
            continue
        row = session.get(Setting, key) or Setting(key=key)
        if key == "channel":
            merged = {**(row.value or {}), **value}
            try:
                merged["len"] = max(10, min(180, int(merged.get("len") or 45)))
            except (TypeError, ValueError):
                merged["len"] = 45
            value = merged
        elif key in ("cost", "conn"):
            value = {**(row.value or {}), **value}
        elif key == "kinds":
            from app.services import kinds

            value = kinds.sanitize_custom(value)
        row.value = value
        session.add(row)
    session.commit()
    return get_studio(session)
