import json
import shutil
import subprocess
import sys
from functools import lru_cache

from fastapi import APIRouter

from app.core.config import BASE_DIR, get_settings
from app.core.responses import ok
from app.models.video import STAGES
from app.services import formats, kinds, tts

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health")
def health():
    return ok({"status": "ok"})


@lru_cache
def _motion() -> tuple[bool, str]:
    """Checked once, in a child process (Playwright can't start inside uvicorn's loop on Windows)."""
    try:
        proc = subprocess.run([sys.executable, "-m", "app.motion.render"], cwd=BASE_DIR, capture_output=True,
                              text=True, timeout=60, check=False)
        found, hint = json.loads(proc.stdout.strip().splitlines()[-1])
        return bool(found), hint
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return False, "تعذّر فحص Chromium"


@router.get("/meta")
def meta():
    s = get_settings()
    motion_ok, motion_hint = _motion() if s.video_style == "motion" else (False, "")
    return ok({
        "ai_enabled": s.ai_on,
        "tts_chain": tts.provider_chain(),
        "ffmpeg": shutil.which(s.ffmpeg_bin) is not None,
        "video_style": s.video_style,
        "motion_available": motion_ok,
        "motion_hint": motion_hint,
        "fal_enabled": bool(s.fal_key),
        "kinds": kinds.public(),
        "stages": STAGES,
        "platforms": formats.PLATFORMS,
        "formats": formats.public(),
    })
