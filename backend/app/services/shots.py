"""The shot design (storyboard) of one video: cached in media/videos/<id>/storyboard.json,
editable by hand from the UI, and previewed live with the same motion template the render uses.

A hand-edited storyboard is kept until the script changes; a generated one is also redone when
the AI setting or the design format changes.
"""
import json
import logging
from pathlib import Path

from app.core.config import get_settings
from app.models import Video
from app.services import formats, kinds, media_tools, storyboard, texts, tts
from app.services.script_parser import Scene, parse_script, script_hash

log = logging.getLogger(__name__)
WORD_SECONDS = 0.42  # speaking pace used when there is no audio yet


def _path(video_id: str) -> Path:
    from app.services.jobs import video_dir

    return video_dir(video_id) / "storyboard.json"


def _auto_key(v: Video) -> str:
    return script_hash(v.script, "ai" if get_settings().ai_on else "auto", storyboard.VERSION, kinds.valid(v.kind))


def _script_key(v: Video) -> str:
    return script_hash(v.script, "manual", storyboard.VERSION)


def cached(v: Video, scenes: list[Scene]) -> tuple[list[dict], str] | None:
    try:
        data = json.loads(_path(v.id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if len(data.get("scenes", [])) != len(scenes):
        return None
    by = data.get("by", "auto")
    key = _script_key(v) if by == "manual" else _auto_key(v)
    return (data["scenes"], by) if data.get("hash") == key else None


def _write(v: Video, designs: list[dict], by: str) -> None:
    p = _path(v.id)
    p.parent.mkdir(parents=True, exist_ok=True)
    key = _script_key(v) if by == "manual" else _auto_key(v)
    p.write_text(json.dumps({"hash": key, "by": by, "scenes": designs}, ensure_ascii=False), encoding="utf-8")


async def design(v: Video, st: dict, scenes: list[Scene], fresh: bool = False) -> tuple[list[dict], str]:
    """The cached design, or a new one (Claude, else automatic)."""
    if not fresh and (hit := cached(v, scenes)):
        return hit
    designs, by = await storyboard.design(scenes, texts.claude_md(st), get_settings().ai_on, kinds.get(v.kind))
    _write(v, designs, by)
    return designs, by


def save_manual(v: Video, raw_scenes: list) -> list[dict]:
    designs = sanitize_all(v, raw_scenes)
    _write(v, designs, "manual")
    return designs


def sanitize_all(v: Video, raw_scenes: list) -> list[dict]:
    scenes = parse_script(v.script)
    raw_scenes = raw_scenes if isinstance(raw_scenes, list) else []
    return [storyboard.sanitize_scene(raw_scenes[i] if i < len(raw_scenes) else None, sc)
            for i, sc in enumerate(scenes)]


def timing(v: Video, scenes: list[Scene]) -> tuple[list[list[dict]], list[float], bool]:
    """(words per scene, scene durations, from_audio). Real timings when the current voice exists,
    otherwise an estimate from the speaking pace."""
    from app.services.jobs import video_dir

    folder = video_dir(v.id) / "audio"
    clips = [folder / f"scene_{i:02d}.mp3" for i in range(len(scenes))]
    fresh = v.audio_hash == script_hash(v.script, tts.voice_signature())
    if fresh and all(c.exists() for c in clips):
        try:
            durations = [max(media_tools.duration(c) + 0.4, 1.2) for c in clips]
            words = [tts.load_words(c, sc.narration, d - 0.4) for c, sc, d in zip(clips, scenes, durations)]
            return words, durations, True
        except Exception as exc:  # noqa: BLE001 - ffprobe trouble: fall back to the estimate
            log.warning("preview timings from audio failed: %s", exc)
    durations = [max(len(sc.narration.split()) * WORD_SECONDS, 1.2) + 0.4 for sc in scenes]
    words = [tts.estimate_words(sc.narration, d - 0.4) for sc, d in zip(scenes, durations)]
    return words, durations, False


def story_theme(v: Video) -> dict[str, str]:
    return kinds.theme(v.kind, get_settings().accent_color)


def preview_story(designs: list[dict], words: list[list[dict]], durations: list[float], theme: dict,
                  fmt: str | None = None) -> dict:
    """The render's story, with fonts served over http so the browser preview can load them."""
    from app.motion import render as motion

    story = motion.build_story(designs, words, durations, theme, formats.valid(fmt))
    story["fonts"] = {"bold": "/motion-fonts/ReadexPro-Bold.ttf", "medium": "/motion-fonts/ReadexPro-Medium.ttf"}
    # the editor picks any icon, so the preview needs them all
    story["icons"] = storyboard.icons()
    return story
