import json
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Body, Depends, Query
from fastapi.responses import PlainTextResponse, Response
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


@router.get("/kinds/export")
def export_kinds(ids: str = Query(""), s: Session = Depends(get_session)):
    """Download the user's templates (all, or the comma-separated ids) as a JSON file."""
    wanted = [i for i in ids.split(",") if i]
    data = kinds.export_file(studio.get_studio(s)["kinds"], wanted)
    if not data["kinds"]:
        raise AppError("not_found", "لا توجد قوالب للتصدير", 404)
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        media_type="application/json; charset=utf-8",
        # No filename here: browsers drop a non-ASCII filename*, and a header name would override
        # the UI's download="<template name>.json".
        headers={"Content-Disposition": "attachment"},
    )


@router.post("/kinds/import")
def import_kinds(payload: Any = Body(...), s: Session = Depends(get_session)):
    """Add the templates of an exported file to the user's own (new ids, renamed if the name is taken)."""
    current = studio.get_studio(s)["kinds"]
    merged, added, skipped = kinds.merge_import(current, payload)
    if not added:
        if len(current) >= kinds.MAX_CUSTOM:
            raise AppError("full", f"وصلت للحد الأقصى ({kinds.MAX_CUSTOM} قالبًا). احذف قالبًا ثم استورد.", 400)
        raise AppError("invalid", "الملف لا يحوي قوالب صالحة", 400)
    studio.patch_studio(s, {"kinds": merged})
    msg = f"استُورد {len(added)} قالب" if len(added) > 1 else f"استُورد القالب «{added[0]}»"
    if skipped:
        msg += f"، وتُخطّي {skipped}"
    return ok({"added": added, "skipped": skipped, "kinds": merged}, msg)
