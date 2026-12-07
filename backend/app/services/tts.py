"""Narration: one audio clip per scene.

Providers, tried in order for TTS_PROVIDER=auto:
  1. ElevenLabs (needs ELEVENLABS_API_KEY)
  2. edge-tts   (free Microsoft neural voices, needs internet)
  3. silent     (no voice; keeps the timing so the video can still be rendered)
"""
import base64
import json
import logging
import os
import re
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.services import media_tools
from app.services.script_parser import Scene

log = logging.getLogger(__name__)


Word = dict  # {"w": word, "s": start seconds, "e": end seconds}

# emoji and pictographs: shown in subtitles, never sent to a voice (it would read or mangle them)
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]+")


def speakable(text: str) -> str:
    return " ".join(_EMOJI.sub(" ", text).split())


def words_from_alignment(chars: list[str], starts: list[float], ends: list[float]) -> list[Word]:
    """ElevenLabs gives one timestamp per character: join them into words."""
    words: list[Word] = []
    cur, s0, e0 = "", 0.0, 0.0
    for ch, st, en in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append({"w": cur, "s": round(s0, 3), "e": round(e0, 3)})
            cur = ""
            continue
        if not cur:
            s0 = st
        cur += ch
        e0 = en
    if cur:
        words.append({"w": cur, "s": round(s0, 3), "e": round(e0, 3)})
    return words


def estimate_words(text: str, seconds: float) -> list[Word]:
    """No timings from the voice: spread the words over the clip by their length."""
    tokens = text.split()
    if not tokens or seconds <= 0:
        return []
    total = sum(len(t) + 1 for t in tokens)
    t, words = 0.0, []
    for tok in tokens:
        d = seconds * (len(tok) + 1) / total
        words.append({"w": tok, "s": round(t, 3), "e": round(t + d, 3)})
        t += d
    return words


async def _elevenlabs(text: str, out: Path, voice_id: str | None = None) -> list[Word]:
    s = get_settings()
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id or s.elevenlabs_voice_id}/with-timestamps"
    async with httpx.AsyncClient(timeout=90) as client:
        r = await client.post(
            url,
            headers={"xi-api-key": s.elevenlabs_api_key},
            json={"text": text, "model_id": s.elevenlabs_model},
        )
        r.raise_for_status()
    data = r.json()
    out.write_bytes(base64.b64decode(data["audio_base64"]))
    al = data.get("alignment") or data.get("normalized_alignment") or {}
    return words_from_alignment(al.get("characters", []), al.get("character_start_times_seconds", []),
                                al.get("character_end_times_seconds", []))


async def _edge(text: str, out: Path, voice: str | None = None, pitch: str = "+0Hz") -> list[Word]:
    import edge_tts

    words: list[Word] = []
    audio = bytearray()
    # aiohttp ignores HTTPS_PROXY by itself: pass it on (needed behind a company or sandbox proxy)
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or None
    comm = edge_tts.Communicate(text, voice or get_settings().edge_voice, pitch=pitch, boundary="WordBoundary",
                                proxy=proxy)
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            st = chunk["offset"] / 1e7  # 100 ns units
            words.append({"w": chunk["text"], "s": round(st, 3), "e": round(st + chunk["duration"] / 1e7, 3)})
    out.write_bytes(bytes(audio))
    return words


def words_path(clip: Path) -> Path:
    return clip.with_suffix(".json")


def load_words(clip: Path, text: str, seconds: float) -> list[Word]:
    """Timings saved with the clip, or an estimate (older clips, silent voice)."""
    p = words_path(clip)
    if p.exists():
        try:
            words = json.loads(p.read_text(encoding="utf-8"))
            if words:
                return words
        except (ValueError, OSError):
            pass
    return estimate_words(text, seconds)


def provider_chain() -> list[str]:
    s = get_settings()
    if s.tts_provider != "auto":
        return [s.tts_provider] if s.tts_provider == "silent" else [s.tts_provider, "silent"]
    chain = ["elevenlabs"] if s.elevenlabs_api_key else []
    return chain + ["edge", "silent"]


def voice_signature() -> str:
    """Everything that changes how the narration sounds; a change means the audio must be redone."""
    s = get_settings()
    return "|".join([",".join(provider_chain()), s.elevenlabs_voice_id, s.elevenlabs_model, s.edge_voice])


def estimate_seconds(scene: Scene) -> float:
    words = len(scene.narration.split())
    return max(scene.planned, words / 2.4 + 0.4, 1.5)


def narrator_voice() -> dict:
    s = get_settings()
    return {"elevenlabs": s.elevenlabs_voice_id, "edge": s.edge_voice}


async def synthesize_scenes(scenes: list[Scene], folder: Path, progress=None,
                            voices: list[dict] | None = None) -> tuple[list[Path], str]:
    """Write scene_XX.mp3 files into folder. Returns (paths, provider used).
    `voices` gives one {elevenlabs, edge} voice per scene (drama characters); default: the narrator."""
    folder.mkdir(parents=True, exist_ok=True)
    chain = provider_chain()
    used = chain[0]
    paths: list[Path] = []
    for i, scene in enumerate(scenes):
        out = folder / f"scene_{i:02d}.mp3"
        voice = voices[i] if voices and i < len(voices) else {}
        while True:
            try:
                words: list[Word] = []
                text = speakable(scene.narration)
                if used == "silent" or not text:
                    media_tools.silence(out, estimate_seconds(scene))
                elif used == "elevenlabs":
                    words = await _elevenlabs(text, out, voice.get("elevenlabs"))
                elif used == "edge":
                    words = await _edge(text, out, voice.get("edge"), voice.get("edge_pitch") or "+0Hz")
                else:
                    raise ValueError(f"unknown TTS provider {used}")
                media_tools.duration(out)  # validates the file
                if words:
                    words_path(out).write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
                break
            except Exception as exc:  # fall back to the next provider
                log.warning("TTS provider %s failed: %s", used, exc)
                nxt = chain.index(used) + 1
                if nxt >= len(chain):
                    raise
                used = chain[nxt]
        paths.append(out)
        if progress:
            await progress((i + 1) / len(scenes))
    return paths, used
