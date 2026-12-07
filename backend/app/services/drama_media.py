"""Pictures and clips for a drama video, generated through fal.ai and cached on disk.

1. A reference portrait per character (generated once per look).
2. A still per shot, made from the portraits of the characters in the frame, so faces stay the same.
3. With "animate" on: each still turned into a short AI video clip.

Every file name carries a hash of what made it, so a re-render only pays for shots that changed.
Without FAL_KEY, labelled placeholder pictures are used (free preview of timing, voices, subtitles).
"""
import asyncio
import logging
from collections.abc import Callable
from pathlib import Path

from app.core.config import get_settings
from app.services import broll, fal
from app.services.drama import Drama, key, motion_prompt, portrait_prompt, shot_prompt

log = logging.getLogger(__name__)


def estimate(d: Drama, durations: list[float] | None = None, animate: bool = False) -> dict:
    """Upper bound in USD (cached pictures cost nothing): images now, video if animated."""
    s = get_settings()
    cast = {c for sh in d.shots for c in sh.cast}
    images = (len(cast) + len(d.shots)) * s.fal_image_cost
    secs = durations or [5.0] * len(d.shots)
    video = sum((2 if x > 5.5 else 1) for x in secs) * s.fal_video_cost
    return {"images": round(images, 2), "video": round(video, 2), "total": round(images + (video if animate else 0), 2)}


async def _limited(jobs: list, limit: int, on_done: Callable[[], None]):
    sem = asyncio.Semaphore(max(1, limit))

    async def one(coro):
        async with sem:
            r = await coro
        on_done()
        return r

    return await asyncio.gather(*(one(j) for j in jobs))


async def make(d: Drama, folder: Path, durations: list[float], animate: bool,
               progress: Callable[[float, str], None]) -> tuple[list[dict | None], list[str]]:
    """One background per shot for the motion template, and notes for the user."""
    s = get_settings()
    folder.mkdir(parents=True, exist_ok=True)
    notes: list[str] = []

    if not fal.enabled():
        notes.append("صور مؤقتة للمعاينة فقط: أضف FAL_KEY في backend/.env لتوليد صور الشخصيات والمشاهد.")
        stills = []
        for sh in d.shots:
            p = folder / f"ph_shot_{sh.index:02d}_{key(sh.image, sh.speaker)}.jpg"
            if not p.exists():
                fal.placeholder_image(p, f"لقطة {sh.index + 1} · {sh.speaker}", sh.image or sh.line, sh.index)
            stills.append(p)
        return [{"kind": "image", "src": p.resolve().as_uri()} for p in stills], notes

    # 1. portraits of the characters that appear in frame
    cast = sorted({c for sh in d.shots for c in sh.cast})
    portraits = {c: folder / "cast" / f"{key(d.style, d.characters[c].look)}.jpg" for c in cast}
    todo = [(c, p) for c, p in portraits.items() if not p.exists()]
    done = [0]

    def tick(stage: str, total: int):
        def f():
            done[0] += 1
            progress(min(1.0, done[0] / max(1, total)), stage)
        return f

    if todo:
        await _limited([fal.image(portrait_prompt(d, d.characters[c]), p, aspect="3:4") for c, p in todo],
                       s.fal_parallel, tick("يرسم الشخصيات", len(todo)))

    # 2. one still per shot, from the portraits of who is in it
    stills = []
    jobs = []
    for sh in d.shots:
        prompt = shot_prompt(d, sh)
        refs = [portraits[c] for c in sh.cast]
        p = folder / f"shot_{sh.index:02d}_{key(prompt, *(r.name for r in refs))}.jpg"
        stills.append(p)
        if not p.exists():
            jobs.append(fal.image(prompt, p, refs or None))
    done[0] = 0
    if jobs:
        await _limited(jobs, s.fal_parallel, tick("يرسم المشاهد", len(jobs)))

    # 3. optional: animate each still
    clips: list[Path | None] = [None] * len(d.shots)
    if animate:
        jobs = []
        for sh, still, sec in zip(d.shots, stills, durations):
            p = folder / f"clip_{sh.index:02d}_{key(still.name, motion_prompt(d, sh), s.fal_video_model, str(sec > 5.5))}.mp4"
            clips[sh.index] = p
            if not p.exists():
                jobs.append(fal.video(motion_prompt(d, sh), still, p, sec))
        done[0] = 0
        if jobs:
            await _limited(jobs, s.fal_parallel, tick("يحرّك المشاهد بالفيديو", len(jobs)))

    _prune(folder, set(stills) | {c for c in clips if c})

    out: list[dict | None] = []
    for sh, still, clip, sec in zip(d.shots, stills, clips, durations):
        if clip:
            out.append(await asyncio.to_thread(broll.background, "video", clip, sec + 0.5,
                                               folder / "frames" / f"shot_{sh.index:02d}", False))
        else:
            out.append({"kind": "image", "src": still.resolve().as_uri()})
    return out, notes


def _prune(folder: Path, keep: set[Path]) -> None:
    """Drop stills and clips of shots that changed (portraits stay: they are reused across edits)."""
    for p in list(folder.glob("shot_*.jpg")) + list(folder.glob("clip_*.mp4")):
        if p not in keep:
            p.unlink(missing_ok=True)
