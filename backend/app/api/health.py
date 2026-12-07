import shutil

from fastapi import APIRouter

from app.core.config import get_settings
from app.core.responses import ok
from app.models.video import PLATFORMS, STAGES
from app.services import tts

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health")
def health():
    return ok({"status": "ok"})


@router.get("/meta")
def meta():
    s = get_settings()
    return ok({
        "ai_enabled": s.ai_on,
        "tts_chain": tts.provider_chain(),
        "ffmpeg": shutil.which(s.ffmpeg_bin) is not None,
        "stages": STAGES,
        "platforms": PLATFORMS,
    })
