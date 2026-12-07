"""Video pipeline rules: what each station needs before the next one opens."""
from typing import Any

from sqlmodel import Session, col, select

from app.core.responses import AppError
from app.models import Video
from app.models.video import STAGES
from app.services import drama, drama_media, fal, formats, jobs, kinds, race, studio, texts


def to_dict(v: Video) -> dict[str, Any]:
    return {
        "id": v.id, "title": v.title, "kind": kinds.valid(v.kind), "format": formats.valid(v.format),
        "stage": v.stage, "stage_name": STAGES[v.stage],
        "script": v.script, "checks": v.checks, "date": v.date, "plat": v.plat,
        "created_at": v.created_at.isoformat(),
        "audio_url": f"/media/{v.audio_path}" if v.audio_path else None,
        "tts_provider": v.tts_provider,
        "video_url": f"/media/{v.video_path}" if v.video_path else None,
        "video_duration": v.video_duration,
        "video_approved": v.video_approved,
        "job": {"kind": v.job_kind, "status": v.job_status, "progress": round(v.job_progress, 3), "message": v.job_message},
        "mode": v.mode,
        "animate": v.animate,
        "genre": v.genre,
        "drama": _drama_info(v) if v.mode == "drama" else None,
        "race": _race_info(v) if v.mode == "race" else None,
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


def create(s: Session, title: str, kind: str | None = None, fmt: str | None = None,
           mode: str = "motion", genre: str = "history") -> Video:
    mode = mode if mode in ("motion", "drama", "race") else "motion"
    genre = genre if mode == "drama" and genre in drama.GENRES else "history"
    # drama and race layouts are made for a vertical frame
    fmt = formats.valid(fmt) if mode == "motion" else "vertical"
    return _save(s, Video(title=title.strip(), kind=kinds.valid(kind), format=fmt, mode=mode, genre=genre))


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
    if data.get("kind") is not None and kinds.valid(data["kind"]) != v.kind:
        _not_busy(v)
        v.kind = kinds.valid(data["kind"])
        _video_outdated(s, v)  # new colours and shot style
    fmt = data.get("format")
    if fmt is not None and v.mode == "motion" and formats.valid(fmt) != v.format:
        _not_busy(v)
        v.format = formats.valid(fmt)
        v.plat = [p for p in v.plat if p in formats.get(v.format)["platforms"]]
        _video_outdated(s, v)  # another frame size
    if data.get("title") is not None:
        v.title = data["title"].strip()
    if data.get("checks") is not None:
        v.checks = (list(data["checks"]) + [False] * 3)[:3]
    if data.get("plat") is not None:
        v.plat = [p for p in formats.get(v.format)["platforms"] if p in data["plat"]]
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
        if v.mode == "drama":
            make = {"cartoon": texts.cartoon_template, "ad": texts.ad_template,
                    "beforeafter": texts.before_after_template}.get(v.genre, texts.drama_template)
            v.script = make(st, v.title)
        elif v.mode == "race":
            v.script = texts.race_template(st, v.title)
        else:
            c = st["channel"]
            v.script = kinds.starter_script(v.kind, v.title, int(c.get("len") or 45), c["cta"])
    v.stage = max(v.stage, 1)
    return _save(s, v)


def advance(s: Session, v: Video) -> Video:
    _not_busy(v)
    st = v.stage
    if st in (0, 1) and not v.script.strip():
        raise AppError("script_required", "اكتب السكربت أولًا")
    if st in (0, 1) and v.mode == "drama" and (probs := drama.problems(drama.parse(v.script))):
        raise AppError("drama_script", " ".join(probs))
    if st in (0, 1) and v.mode == "race" and (errs := race.parse(v.script).errors):
        raise AppError("race_data", " ".join(errs))
    if st == 2 and not all(v.checks):
        raise AppError("checks_required", "أكمل بنود الاعتماد الثلاثة")
    if st == 3 and not v.audio_path and v.mode != "race":  # a race has music only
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
    if kind == "voice" and v.mode == "race":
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
    plat = [p for p in formats.get(v.format)["platforms"] if p in plat]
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


def _scenes_or_fail(v: Video):
    from app.services.script_parser import parse_script

    if v.stage < 3:
        raise AppError("not_approved", "اعتمد السكربت أولًا")
    scenes = parse_script(v.script)
    if not scenes:
        raise AppError("script_required", "السكربت فاضي")
    return scenes


async def storyboard(s: Session, v: Video, fresh: bool = False) -> dict[str, Any]:
    """The shot design with what the editor needs: narration words, timings and a preview story."""
    from app.services import shots
    from app.services import storyboard as sb

    scenes = _scenes_or_fail(v)
    if fresh:
        _not_busy(v)
    designs, by = await shots.design(v, studio.get_studio(s), scenes, fresh=fresh)
    if fresh:
        _video_outdated(s, v)
    return _storyboard_dict(v, scenes, designs, by, sb)


def _storyboard_dict(v: Video, scenes, designs, by, sb) -> dict[str, Any]:
    from app.services import shots

    words, durations, from_audio = shots.timing(v, scenes)
    return {
        "by": by,
        "timing": "audio" if from_audio else "estimate",
        "types": list(sb.TYPES),
        "icons": sorted(sb.icons()),
        "scenes": [{"narration": sc.narration, "onscreen": sc.onscreen, "words": sc.narration.split(), **d}
                   for sc, d in zip(scenes, designs)],
        "story": shots.preview_story(designs, words, durations, shots.story_theme(v), v.format),
    }


def _video_outdated(s: Session, v: Video) -> None:
    """A new design means the rendered video no longer matches it."""
    if not v.video_path:
        return
    jobs.remove_video_files(v.id)
    v.video_path = v.video_hash = v.video_duration = None
    v.video_approved = False
    if v.job_status in ("done", "error"):
        v.job_status, v.job_message, v.job_progress = "idle", None, 0.0
    if v.stage >= 5:
        v.stage = 4
    _save(s, v)


def save_storyboard(s: Session, v: Video, raw: list) -> dict[str, Any]:
    from app.services import shots
    from app.services import storyboard as sb

    _not_busy(v)
    scenes = _scenes_or_fail(v)
    designs = shots.save_manual(v, raw)
    _video_outdated(s, v)
    return _storyboard_dict(v, scenes, designs, "manual", sb)


def preview_storyboard(v: Video, raw: list) -> dict[str, Any]:
    """Unsaved edits -> a preview story (sanitized exactly as a save would)."""
    from app.services import shots

    scenes = _scenes_or_fail(v)
    designs = shots.sanitize_all(v, raw)
    words, durations, _ = shots.timing(v, scenes)
    return {"scenes": designs, "story": shots.preview_story(designs, words, durations, shots.story_theme(v), v.format)}
