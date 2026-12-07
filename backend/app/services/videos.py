"""Video pipeline rules: what each station needs before the next one opens."""
from typing import Any

from sqlmodel import Session, col, select

from app.core.responses import AppError
from app.models import Video
from app.models.video import PLATFORMS, STAGES
from app.services import drama, drama_media, fal, jobs, race, studio, texts


def to_dict(v: Video) -> dict[str, Any]:
    return {
        "id": v.id, "title": v.title, "stage": v.stage, "stage_name": STAGES[v.stage],
        "script": v.script, "checks": v.checks, "date": v.date, "plat": v.plat,
        "created_at": v.created_at.isoformat(),
        "audio_url": f"/media/{v.audio_path}" if v.audio_path else None,
        "tts_provider": v.tts_provider,
        "video_url": f"/media/{v.video_path}" if v.video_path else None,
        "video_duration": v.video_duration,
        "video_approved": v.video_approved,
        "job": {"kind": v.job_kind, "status": v.job_status, "progress": round(v.job_progress, 3), "message": v.job_message},
        "kind": v.kind,
        "animate": v.animate,
        "genre": v.genre,
        "drama": _drama_info(v) if v.kind == "drama" else None,
        "race": _race_info(v) if v.kind == "race" else None,
    }


def _race_info(v: Video) -> dict:
    r = race.parse(v.script)
    return {"items": len(r.items), "periods": len(r.periods), "first": r.periods[0] if r.periods else "",
            "last": r.periods[-1] if r.periods else "", "problems": r.errors if v.script.strip() else [],
            "flags": sum(1 for it in r.items if it.flag)}


def _drama_info(v: Video) -> dict:
    d = drama.parse(v.script)
    return {"shots": len(d.shots), "characters": sorted(d.characters), "problems": drama.problems(d) if v.script.strip() else [],
            "cost": drama_media.estimate(d), "fal": fal.enabled()}


def list_videos(s: Session) -> list[Video]:
    return list(s.exec(select(Video).where(Video.deleted == False).order_by(col(Video.created_at).desc())).all())  # noqa: E712


def get(s: Session, video_id: str, include_deleted: bool = False) -> Video:
    v = s.get(Video, video_id)
    if v is None or (v.deleted and not include_deleted):
        raise AppError("not_found", "الفيديو غير موجود", 404)
    return v


def _save(s: Session, v: Video) -> Video:
    s.add(v)
    s.commit()
    s.refresh(v)
    return v


def _not_busy(v: Video) -> None:
    if jobs.is_running(v.id):
        raise AppError("busy", "انتظر حتى ينتهي التوليد الجاري")


def create(s: Session, title: str, kind: str = "motion", genre: str = "history") -> Video:
    kind = kind if kind in ("motion", "drama", "race") else "motion"
    genre = genre if kind == "drama" and genre in ("history", "cartoon") else "history"
    return _save(s, Video(title=title.strip(), kind=kind, genre=genre))


def update(s: Session, v: Video, data: dict[str, Any]) -> Video:
    if "script" in data and data["script"] is not None and data["script"] != v.script:
        _not_busy(v)
        v.script = data["script"]
        _invalidate_media(v)
    if data.get("animate") is not None and bool(data["animate"]) != v.animate:
        _not_busy(v)
        v.animate = bool(data["animate"])
        # the voice still fits; the video must be made again with (or without) the moving clips
        v.video_path = v.video_hash = v.video_duration = None
        v.video_approved = False
        if v.stage >= 5:
            v.stage = 4
    if data.get("title") is not None:
        v.title = data["title"].strip()
    if data.get("checks") is not None:
        v.checks = (list(data["checks"]) + [False] * 3)[:3]
    if data.get("plat") is not None:
        v.plat = [p for p in PLATFORMS if p in data["plat"]]
    if data.get("date") is not None:
        v.date = data["date"]
    return _save(s, v)


def _invalidate_media(v: Video) -> None:
    """A new script means the voice and the video no longer match it."""
    v.audio_path = v.audio_hash = v.tts_provider = None
    v.video_path = v.video_hash = v.video_duration = None
    v.video_approved = False
    if v.job_status in ("done", "error"):
        v.job_status, v.job_message, v.job_progress = "idle", None, 0.0
    if v.stage >= 4:
        v.stage = 3


def set_script(s: Session, v: Video, script: str) -> Video:
    v = update(s, v, {"script": script})
    if v.stage == 0:
        v.stage = 1
    return _save(s, v)


def use_template(s: Session, v: Video) -> Video:
    if not v.script.strip():
        st = studio.get_studio(s)
        drama_make = texts.cartoon_template if v.genre == "cartoon" else texts.drama_template
        make = {"drama": drama_make, "race": texts.race_template}.get(v.kind, texts.template_script)
        v.script = make(st, v.title)
    v.stage = max(v.stage, 1)
    return _save(s, v)


def advance(s: Session, v: Video) -> Video:
    _not_busy(v)
    st = v.stage
    if st in (0, 1) and not v.script.strip():
        raise AppError("script_required", "اكتب السكربت أولًا")
    if st in (0, 1) and v.kind == "drama" and (probs := drama.problems(drama.parse(v.script))):
        raise AppError("drama_script", " ".join(probs))
    if st in (0, 1) and v.kind == "race" and (errs := race.parse(v.script).errors):
        raise AppError("race_data", " ".join(errs))
    if st == 2 and not all(v.checks):
        raise AppError("checks_required", "أكمل بنود الاعتماد الثلاثة")
    if st == 3 and not v.audio_path and v.kind != "race":  # a race has music only
        raise AppError("voice_required", "ولّد الصوت أولًا")
    if st == 4:
        raise AppError("watch_required", "ولّد الفيديو وشاهده ثم وافق عليه قبل الجدولة")
    if st >= 5:
        raise AppError("use_schedule", "استعمل زر الجدولة")
    v.stage = st + 1
    return _save(s, v)


def back_to_script(s: Session, v: Video) -> Video:
    _not_busy(v)
    v.stage, v.checks = 1, [False, False, False]
    return _save(s, v)


def start_job(s: Session, v: Video, kind: str) -> Video:
    _not_busy(v)
    if v.stage < 3:
        raise AppError("not_approved", "اعتمد السكربت أولًا")
    if not v.script.strip():
        raise AppError("script_required", "السكربت فاضي")
    if kind == "voice" and v.kind == "race":
        raise AppError("no_voice", "سباق الأعمدة بلا تعليق صوتي، فيه موسيقى فقط")
    if kind == "render":
        # regenerating from the schedule step takes the video back to review
        v.stage = 4
        v.video_approved = False
        _save(s, v)
    jobs.start(v.id, kind)
    s.refresh(v)
    return v


def approve_video(s: Session, v: Video) -> Video:
    _not_busy(v)
    if v.stage != 4:
        raise AppError("wrong_stage", "الفيديو ليس في مرحلة المراجعة")
    if not v.video_path:
        raise AppError("video_required", "ولّد الفيديو أولًا")
    v.video_approved = True
    v.stage = 5
    return _save(s, v)


def schedule(s: Session, v: Video, date: str, plat: list[str]) -> Video:
    if v.stage != 5:
        raise AppError("wrong_stage", "الفيديو ليس في مرحلة الجدولة")
    if not (v.video_path and v.video_approved):
        raise AppError("watch_required", "شاهد الفيديو المولّد ووافق عليه قبل الجدولة")
    plat = [p for p in PLATFORMS if p in plat]
    if not plat:
        raise AppError("platform_required", "اختر منصة واحدة على الأقل")
    v.date, v.plat, v.stage = date, plat, 6
    return _save(s, v)


def reopen(s: Session, v: Video) -> Video:
    if v.stage != 6:
        raise AppError("wrong_stage", "الفيديو غير مجدول")
    v.stage = 5
    return _save(s, v)


def soft_delete(s: Session, v: Video) -> Video:
    _not_busy(v)
    v.deleted = True
    return _save(s, v)


def restore(s: Session, v: Video) -> Video:
    v.deleted = False
    return _save(s, v)
