"""Settings read from backend/.env (see .env.example)."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    database_url: str = f"sqlite:///{BASE_DIR / 'studio.db'}"
    media_dir: Path = BASE_DIR / "media"
    fonts_dir: Path = BASE_DIR / "assets" / "fonts"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Claude (ideas + scripts). Leave the key empty to hide the AI buttons,
    # or set AI_ENABLED=true when signed in with `ant auth login`.
    anthropic_api_key: str = ""
    ai_enabled: bool | None = None
    claude_model: str = "claude-opus-5-5"

    # Voice: auto = ElevenLabs if a key is set, else edge-tts, else silence.
    tts_provider: str = "auto"  # auto | elevenlabs | edge | silent
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = "21m00Tcm4TlvDq8ikWAM"
    elevenlabs_model: str = "eleven_multilingual_v2"
    edge_voice: str = "ar-SA-HamedNeural"

    # Video: motion = animated scenes drawn in headless Chromium (needs `playwright install chromium`),
    # classic = one still per scene. Motion falls back to classic if Chromium can't start.
    video_style: str = "motion"  # motion | classic
    accent_color: str = ""  # empty: each video template has its own colour
    chromium_path: str = ""  # optional: a Chromium binary to use instead of Playwright's own

    # Real footage behind the motion scenes: Pexels videos (photos as fallback). Free key: pexels.com/api
    pexels_api_key: str = ""
    broll: bool = True  # set false to keep the plain dark background even with a key

    # Historical drama videos: AI images (consistent characters) and optional AI video, through fal.ai.
    fal_key: str = ""
    fal_image_model: str = "fal-ai/nano-banana"  # text -> image (portraits, shots without characters)
    fal_edit_model: str = "fal-ai/nano-banana/edit"  # reference portraits + prompt -> shot (same faces)
    fal_video_model: str = "fal-ai/kling-video/v2.1/standard/image-to-video"
    fal_parallel: int = 3  # images/clips generated at the same time
    fal_image_cost: float = 0.04  # USD per image, for the estimate shown before generating
    fal_video_cost: float = 0.28  # USD per 5 seconds of video

    # Sound under the narration: music from assets/music (else a generated loop) + whooshes on shot changes.
    music: str = "auto"  # auto | off
    music_dir: Path = BASE_DIR / "assets" / "music"
    music_volume: float = 0.35
    sfx: bool = True
    sfx_volume: float = 0.35

    ffmpeg_bin: str = "ffmpeg"
    ffprobe_bin: str = "ffprobe"

    @property
    def ai_on(self) -> bool:
        return self.ai_enabled if self.ai_enabled is not None else bool(self.anthropic_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
