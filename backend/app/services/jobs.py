"""Background voice and render jobs. State lives on the Video row so the UI can poll it."""
import asyncio
import logging
import shutil
import time
from pathlib import Path

from sqlmodel import Session

from app.core.config import get_settings
from app.core.db import engine
from app.models import Video
from app.services import media_tools, render, studio, tts
from app.services.script_parser import parse_script, script_hash

log = logging.getLogger(__name__)
_tasks: dict[str, asyncio.Task] = {}


def video_dir(video_id: str) -> Path:
    return get_settings().media_dir / "videos" / video_id


def rel(path: Path) -> str:
    return path.relative_to(get_settings().media_dir).as_posix()


def _update(video_id: str, **fields) -> None:
    with Session(engine) as s:
        v = s.get(Video, video_id)
        if v is None:
            return
        for k, val in fields.items():
            setattr(v, k, val)
        s.add(v)
        s.commit()


def _load(video_id: str) -> tuple[Video, dict]:
    with Session(engine) as s:
        v = s.get(Video, video_id)
        if v is None:
            raise LookupError(video_id)
        st = studio.get_studio(s)
        s.expunge(v)
        return v, st


def is_running(video_id: str) -> bool:
    t = _tasks.get(video_id)
    return t is not None and not t.done()


def start(video_id: str, kind: str) -> None:
    """Must be called from the event loop (async endpoint)."""
    _update(video_id, job_kind=kind, job_status="running", job_progress=0.0,
            job_message="يولّد الصوت…" if kind == "voice" else "يجهّز المشاهد…")
    coro = _voice(video_id) if kind == "voice" else _render(video_id)
    _tasks[video_id] = asyncio.create_task(_guard(video_id, coro))


async def _guard(video_id: str, coro) -> None:
    try:
        await coro
    except Exception as exc:  # surface any failure in the UI
        log.exception("job failed for %s", video_id)
        _update(video_id, job_status="error", job_message=f"تعذّر الإكمال: {str(exc)[:300]}")


async def _ensure_voice(v: Video, lo: float, hi: float) -> tuple[list[Path], str]:
    """Reuse the narration if neither the script nor the voice settings changed, otherwise synthesize it."""
    scenes = parse_script(v.script)
    if not scenes:
        raise ValueError("السكربت فاضي")
    h = script_hash(v.script, tts.voice_signature())
    folder = video_dir(v.id) / "audio"
    clips = [folder / f"scene_{i:02d}.mp3" for i in range(len(scenes))]
    if v.audio_hash == h and all(c.exists() for c in clips) and v.tts_provider:
        return clips, v.tts_provider

    if folder.exists():
        shutil.rmtree(folder)

    async def prog(p: float) -> None:
        _update(v.id, job_progress=lo + (hi - lo) * p)

    clips, provider = await tts.synthesize_scenes(scenes, folder, prog)
    narration = video_dir(v.id) / "narration.mp3"
    await asyncio.to_thread(media_tools.concat_audio, clips, narration)
    _update(v.id, audio_path=rel(narration), audio_hash=h, tts_provider=provider)
    return clips, provider


def _voice_note(provider: str) -> str | None:
    if provider == "silent":
        return "لم يتوفر مولّد صوت (تحقق من الإنترنت أو مفتاح ElevenLabs)، فوُلّد بدون صوت مع الحفاظ على التوقيت."
    return None


async def _voice(video_id: str) -> None:
    v, _ = _load(video_id)
    _, provider = await _ensure_voice(v, 0.0, 0.95)
    _update(video_id, job_status="done", job_progress=1.0, job_message=_voice_note(provider))


async def _render(video_id: str) -> None:
    v, st = _load(video_id)
    scenes = parse_script(v.script)
    if not scenes:
        raise ValueError("السكربت فاضي")
    base = video_dir(v.id)

    _update(video_id, job_message="يولّد الصوت…", job_progress=0.02)
    clips, provider = await _ensure_voice(v, 0.02, 0.35)

    _update(video_id, job_message="يرسم المشاهد…", job_progress=0.36)
    frames = await asyncio.to_thread(render.draw_frames, scenes, base / "frames", st["channel"]["name"])
    durations = await asyncio.to_thread(render.scene_durations, clips)

    seg_dir = base / "segments"
    if seg_dir.exists():
        shutil.rmtree(seg_dir)
    seg_dir.mkdir(parents=True)
    segments = []
    for i, (fr, au, sec) in enumerate(zip(frames, clips, durations)):
        _update(video_id, job_message=f"يرندر المشهد {i + 1} من {len(scenes)}…",
                job_progress=0.4 + 0.55 * i / len(scenes))
        seg = seg_dir / f"seg_{i:02d}.mp4"
        await asyncio.to_thread(render.encode_segment, fr, au, sec, seg)
        segments.append(seg)

    _update(video_id, job_message="يجمع الفيديو…", job_progress=0.96)
    h = script_hash(v.script, st["channel"]["name"], provider)
    out = base / f"video_{h}_{int(time.time())}.mp4"  # new URL per render, so browsers never show a cached copy
    for old in base.glob("video_*.mp4"):
        old.unlink(missing_ok=True)
    await asyncio.to_thread(render.concat_segments, segments, out)
    shutil.rmtree(seg_dir, ignore_errors=True)
    total = await asyncio.to_thread(media_tools.duration, out)

    _update(video_id, video_path=rel(out), video_hash=h, video_duration=round(total, 2), video_approved=False,
            job_status="done", job_progress=1.0, job_message=_voice_note(provider))


def reset_interrupted() -> None:
    """Jobs don't survive a restart: mark them as failed so the user can retry."""
    from sqlmodel import select

    with Session(engine) as s:
        for v in s.exec(select(Video).where(Video.job_status == "running")).all():
            v.job_status = "error"
            v.job_message = "توقف التوليد لأن الخادم أُعيد تشغيله، أعد المحاولة."
            s.add(v)
        s.commit()


def remove_media(video_id: str) -> None:
    shutil.rmtree(video_dir(video_id), ignore_errors=True)
