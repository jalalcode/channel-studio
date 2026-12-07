"""Background voice and render jobs. State lives on the Video row so the UI can poll it."""
import asyncio
import json
import logging
import shutil
import time
from pathlib import Path

from sqlmodel import Session

from app.core.config import get_settings
from app.core.db import engine
from app.models import Video
from app.services import broll, drama, drama_media, media_tools, race, render, soundtrack, storyboard, studio, texts, tts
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


def _scenes(v: Video):
    """(scenes, one voice per scene or None, the parsed drama or None) for either kind of video."""
    if v.kind == "drama":
        d = drama.parse(v.script)
        if probs := drama.problems(d):
            raise ValueError(" ".join(probs))
        return d.scenes(), drama.cast_voices(d, tts.narrator_voice()), d
    scenes = parse_script(v.script)
    if not scenes:
        raise ValueError("السكربت فاضي")
    return scenes, None, None


async def _ensure_voice(v: Video, lo: float, hi: float) -> tuple[list[Path], str]:
    """Reuse the narration if neither the script nor the voice settings changed, otherwise synthesize it."""
    scenes, voices, _ = _scenes(v)
    h = script_hash(v.script, tts.voice_signature())
    folder = video_dir(v.id) / "audio"
    clips = [folder / f"scene_{i:02d}.mp3" for i in range(len(scenes))]
    if v.audio_hash == h and all(c.exists() for c in clips) and v.tts_provider:
        return clips, v.tts_provider

    if folder.exists():
        shutil.rmtree(folder)

    async def prog(p: float) -> None:
        _update(v.id, job_progress=lo + (hi - lo) * p)

    clips, provider = await tts.synthesize_scenes(scenes, folder, prog, voices)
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


async def _design(v: Video, st: dict, scenes) -> tuple[list[dict], str]:
    """Scene designs, cached next to the media until the script (or the AI setting) changes."""
    use_ai = get_settings().ai_on
    h = script_hash(v.script, "ai" if use_ai else "auto", storyboard.VERSION)
    path = video_dir(v.id) / "storyboard.json"
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
        if cached.get("hash") == h and len(cached.get("scenes", [])) == len(scenes):
            return cached["scenes"], cached.get("by", "auto")
    except (OSError, ValueError):
        pass
    designs, by = await storyboard.design(scenes, texts.claude_md(st), use_ai)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"hash": h, "by": by, "scenes": designs}, ensure_ascii=False), encoding="utf-8")
    return designs, by


async def _render_motion(video_id: str, v: Video, st: dict, scenes, clips: list[Path], durations: list[float],
                         out: Path, notes: list[str]) -> str:
    """Animated video: footage + motion scenes + captions, over narration, music and effects.
    Returns how the scenes were designed ("claude" | "auto"); adds user-facing notes to `notes`."""
    from app.motion import render as motion

    base = video_dir(v.id)
    _update(video_id, job_message="يصمم المشاهد…", job_progress=0.36)
    designs, by = await _design(v, st, scenes)

    footage = base / "footage"
    shutil.rmtree(footage, ignore_errors=True)
    backgrounds = None
    if broll.enabled():
        _update(video_id, job_message="يجلب لقطات الفيديو…", job_progress=0.37)
        queries = [d.get("broll") or storyboard.guess_broll(f"{sc.narration} {sc.onscreen}", i)
                   for i, (d, sc) in enumerate(zip(designs, scenes))]
        backgrounds, failed = await broll.prepare(
            queries, durations, footage, lambda p: _update(video_id, job_progress=0.37 + 0.05 * p))
        if failed == len(scenes):
            notes.append("تعذّر جلب لقطات الفيديو من Pexels (تحقق من المفتاح والإنترنت)، فاستُعملت الخلفية الداكنة.")
        elif failed:
            notes.append(f"لم توجد لقطات فيديو لـ {failed} من {len(scenes)} مشاهد، فظهرت بالخلفية الداكنة.")

    words = [tts.load_words(c, sc.narration, d - 0.4) for c, sc, d in zip(clips, scenes, durations)]
    story = motion.build_story(designs, words, durations, get_settings().accent_color, backgrounds)
    story_path = base / "story.json"
    story_path.write_text(json.dumps(story, ensure_ascii=False), encoding="utf-8")
    narration = base / "narration_timeline.wav"
    soundtrack_path = base / "soundtrack.wav"
    await asyncio.to_thread(motion.mix_audio, clips, durations, narration)
    _update(video_id, job_message="يضيف الموسيقى والمؤثرات…", job_progress=0.43)
    shot_starts = [sh["start"] for sh in story["shots"][1:]]
    await asyncio.to_thread(soundtrack.mix, narration, story["duration"], shot_starts, v.id, soundtrack_path)

    total = round(story["duration"] * motion.FPS)

    def on_progress(p: float) -> None:
        _update(video_id, job_message=f"يرسم الإطار {round(p * total)} من {total}…", job_progress=0.45 + 0.53 * p)

    _update(video_id, job_message="يفتح المتصفح للرسم…", job_progress=0.45)
    try:
        await asyncio.to_thread(motion.run_cli, story_path, soundtrack_path, out, on_progress)
    finally:
        narration.unlink(missing_ok=True)
        soundtrack_path.unlink(missing_ok=True)
        shutil.rmtree(footage, ignore_errors=True)
    return by


async def _render_classic(video_id: str, v: Video, st: dict, scenes, clips: list[Path], durations: list[float],
                          out: Path) -> None:
    """One still per scene with a slow zoom (no browser needed)."""
    base = video_dir(v.id)
    _update(video_id, job_message="يرسم المشاهد…", job_progress=0.36)
    frames = await asyncio.to_thread(render.draw_frames, scenes, base / "frames", st["channel"]["name"])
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
    await asyncio.to_thread(render.concat_segments, segments, out)
    shutil.rmtree(seg_dir, ignore_errors=True)


async def _render_drama(video_id: str, v: Video, st: dict, d, clips: list[Path], durations: list[float],
                        out: Path, notes: list[str]) -> None:
    """AI pictures (or clips) per shot, voiced lines with subtitles, dramatic music."""
    from app.motion import render as motion

    base = video_dir(v.id)
    folder = base / "drama"

    def on_media(p: float, stage: str) -> None:
        _update(video_id, job_message=f"{stage}… {round(p * 100)}%", job_progress=0.36 + 0.3 * p)

    _update(video_id, job_message="يجهّز الصور…", job_progress=0.36)
    backgrounds, media_notes = await drama_media.make(d, folder, durations, v.animate, on_media)
    notes.extend(media_notes)
    words = [tts.load_words(c, sh.line, dur - 0.4) for c, sh, dur in zip(clips, d.shots, durations)]
    story = motion.build_drama_story(d.shots, words, durations, get_settings().accent_color, backgrounds,
                                     st["channel"].get("name", ""), d.genre)
    story_path = base / "story.json"
    story_path.write_text(json.dumps(story, ensure_ascii=False), encoding="utf-8")
    narration = base / "narration_timeline.wav"
    soundtrack_path = base / "soundtrack.wav"
    await asyncio.to_thread(motion.mix_audio, clips, durations, narration)
    _update(video_id, job_message="يضيف الموسيقى…", job_progress=0.67)
    mood = "cartoon" if d.genre == drama.CARTOON else "drama"
    await asyncio.to_thread(soundtrack.mix, narration, story["duration"], [], v.id, soundtrack_path, mood)
    total = round(story["duration"] * motion.FPS)

    def on_progress(p: float) -> None:
        _update(video_id, job_message=f"يرسم الإطار {round(p * total)} من {total}…", job_progress=0.7 + 0.28 * p)

    try:
        await asyncio.to_thread(motion.run_cli, story_path, soundtrack_path, out, on_progress)
    finally:
        narration.unlink(missing_ok=True)
        soundtrack_path.unlink(missing_ok=True)
        shutil.rmtree(folder / "frames", ignore_errors=True)


async def _render_race(video_id: str, v: Video, st: dict) -> None:
    """Bar chart race: the data animated in Chromium, with music (no narration)."""
    from app.motion import render as motion

    r = race.parse(v.script)
    if r.errors:
        raise ValueError(" ".join(r.errors))
    s = get_settings()
    base = video_dir(v.id)
    base.mkdir(parents=True, exist_ok=True)
    fonts = {"bold": (s.fonts_dir / "ReadexPro-Bold.ttf").resolve().as_uri(),
             "medium": (s.fonts_dir / "ReadexPro-Medium.ttf").resolve().as_uri()}
    story = race.story(r, float(st["channel"].get("len") or 45), s.accent_color, fonts, st["channel"].get("name", ""))
    story_path = base / "story.json"
    story_path.write_text(json.dumps(story, ensure_ascii=False), encoding="utf-8")
    silence, music = base / "silence.mp3", base / "soundtrack.wav"
    _update(video_id, job_message="يجهّز الموسيقى…", job_progress=0.05)
    await asyncio.to_thread(media_tools.silence, silence, story["duration"])
    await asyncio.to_thread(soundtrack.mix, silence, story["duration"], [], v.id, music, "race", 1.0)
    h = script_hash(v.script, st["channel"]["name"], "race")
    out = base / f"video_{h}_{int(time.time())}.mp4"
    for old in base.glob("video_*.mp4"):
        old.unlink(missing_ok=True)
    total = round(story["duration"] * motion.FPS)

    def on_progress(p: float) -> None:
        _update(video_id, job_message=f"يرسم الإطار {round(p * total)} من {total}…", job_progress=0.1 + 0.88 * p)

    try:
        await asyncio.to_thread(motion.run_cli, story_path, music, out, on_progress)
    finally:
        silence.unlink(missing_ok=True)
        music.unlink(missing_ok=True)
    dur = await asyncio.to_thread(media_tools.duration, out)
    note = "تحقق من الأرقام ومصدرها قبل النشر." if "تجريبية" in r.source or not r.source else None
    _update(video_id, video_path=rel(out), video_hash=h, video_duration=round(dur, 2), video_approved=False,
            job_status="done", job_progress=1.0, job_message=note)


async def _render(video_id: str) -> None:
    v, st = _load(video_id)
    if v.kind == "race":
        await _render_race(video_id, v, st)
        return
    scenes, _, parsed = _scenes(v)
    base = video_dir(v.id)

    _update(video_id, job_message="يولّد الصوت…", job_progress=0.02)
    clips, provider = await _ensure_voice(v, 0.02, 0.35)
    durations = await asyncio.to_thread(render.scene_durations, clips)

    style = "drama" if v.kind == "drama" else get_settings().video_style
    h = script_hash(v.script, st["channel"]["name"], provider, style, "animate" if v.animate else "")
    out = base / f"video_{h}_{int(time.time())}.mp4"  # new URL per render, so browsers never show a cached copy
    for old in base.glob("video_*.mp4"):
        old.unlink(missing_ok=True)

    notes = [n for n in [_voice_note(provider)] if n]
    if style == "drama":
        await _render_drama(video_id, v, st, parsed, clips, durations, out, notes)
    elif style == "motion":
        try:
            by = await _render_motion(video_id, v, st, scenes, clips, durations, out, notes)
            if by == "auto" and get_settings().ai_on:
                notes.append("تعذّر تصميم المشاهد بـ Claude، فاستُعمل التصميم التلقائي.")
        except Exception as exc:  # noqa: BLE001 - any browser problem: fall back to the classic video
            log.warning("motion render failed, using classic: %s", exc)
            out.unlink(missing_ok=True)
            notes.append("تعذّر تشغيل المتصفح للفيديو المتحرك، فوُلّد الفيديو الكلاسيكي. "
                         "شغّل مرة واحدة: uv run playwright install chromium")
            await _render_classic(video_id, v, st, scenes, clips, durations, out)
    else:
        await _render_classic(video_id, v, st, scenes, clips, durations, out)

    total = await asyncio.to_thread(media_tools.duration, out)
    _update(video_id, video_path=rel(out), video_hash=h, video_duration=round(total, 2), video_approved=False,
            job_status="done", job_progress=1.0, job_message=" ".join(notes) or None)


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
