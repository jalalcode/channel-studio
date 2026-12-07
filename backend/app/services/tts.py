"""Narration: one audio clip per scene.

Providers, tried in order for TTS_PROVIDER=auto:
  1. ElevenLabs (needs ELEVENLABS_API_KEY)
  2. edge-tts   (free Microsoft neural voices, needs internet)
  3. silent     (no voice; keeps the timing so the video can still be rendered)
"""
import logging
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.services import media_tools
from app.services.script_parser import Scene

log = logging.getLogger(__name__)


async def _elevenlabs(text: str, out: Path) -> None:
    s = get_settings()
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{s.elevenlabs_voice_id}"
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            url,
            headers={"xi-api-key": s.elevenlabs_api_key, "accept": "audio/mpeg"},
            json={"text": text, "model_id": s.elevenlabs_model},
        )
        r.raise_for_status()
        out.write_bytes(r.content)


async def _edge(text: str, out: Path) -> None:
    import edge_tts

    await edge_tts.Communicate(text, get_settings().edge_voice).save(str(out))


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


async def synthesize_scenes(scenes: list[Scene], folder: Path, progress=None) -> tuple[list[Path], str]:
    """Write scene_XX.mp3 files into folder. Returns (paths, provider used)."""
    folder.mkdir(parents=True, exist_ok=True)
    chain = provider_chain()
    used = chain[0]
    paths: list[Path] = []
    for i, scene in enumerate(scenes):
        out = folder / f"scene_{i:02d}.mp3"
        while True:
            try:
                if used == "silent" or not scene.narration:
                    media_tools.silence(out, estimate_seconds(scene))
                elif used == "elevenlabs":
                    await _elevenlabs(scene.narration, out)
                elif used == "edge":
                    await _edge(scene.narration, out)
                else:
                    raise ValueError(f"unknown TTS provider {used}")
                media_tools.duration(out)  # validates the file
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
