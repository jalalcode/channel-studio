from urllib.parse import quote

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlmodel import Session

from app.core.db import get_session
from app.core.responses import AppError, ok
from app.schemas.studio import StudioPatch
from app.services import kinds, storyboard, studio, texts, videos

router = APIRouter(prefix="/api/studio", tags=["studio"])


def _texts(s: Session) -> dict:
    st = studio.get_studio(s)
    first = next((v.title for v in videos.list_videos(s) if v.stage == 0), None)
    return {
        "md": texts.claude_md(st),
        "produce": texts.produce_md(st),
        "setup": texts.setup_prompt(st, first),
        "agents": [texts.agent_file(st, a) for a in st["agents"]],
    }


@router.get("")
def get_studio(s: Session = Depends(get_session)):
    return ok(studio.get_studio(s))


@router.patch("")
def patch_studio(body: StudioPatch, s: Session = Depends(get_session)):
    return ok(studio.patch_studio(s, body.model_dump(exclude_none=True)), "تم الحفظ")


@router.get("/texts")
def get_texts(s: Session = Depends(get_session)):
    return ok(_texts(s))


FILES = {"CLAUDE.md": "md", "produce.md": "produce"}


@router.get("/files/{name}")
def download(name: str, s: Session = Depends(get_session)):
    if name not in FILES:
        raise AppError("not_found", "الملف غير موجود", 404)
    return PlainTextResponse(
        _texts(s)[FILES[name]],
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}"},
    )


@router.get("/kinds")
def get_kinds(s: Session = Depends(get_session)):
    """For the template editor: the user's kinds as stored, and the built-in ones in the same shape."""
    st = studio.get_studio(s)
    return ok({
        "custom": st["kinds"],
        "builtin": {k: kinds.builtin_as_custom(k) for k in kinds.KINDS},
        "len": int(st["channel"]["len"]),
    })


@router.get("/icons")
def get_icons():
    return ok(storyboard.icons())
