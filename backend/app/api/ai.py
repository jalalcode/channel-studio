from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.core.db import get_session
from app.core.responses import ok
from app.models import Video
from app.services import ai, studio, texts
from app.services import videos as svc

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/ideas")
async def ideas(s: Session = Depends(get_session)):
    st = studio.get_studio(s)
    titles = await ai.ideas(texts.claude_md(st), [v.title for v in svc.list_videos(s)])
    created = [svc.create(s, t) for t in reversed(titles)]
    return ok([svc.to_dict(v) for v in reversed(created)], f"أُضيفت {len(created)} أفكار")


@router.post("/videos/{video_id}/script")
async def write_script(video_id: str, s: Session = Depends(get_session)):
    v: Video = svc.get(s, video_id)
    st = studio.get_studio(s)
    if v.kind == "race":
        text = await ai.race_data(texts.claude_md(st), v.title)
    elif v.kind == "drama":
        text = await ai.drama_script(texts.claude_md(st), v.title, int(st["channel"]["len"]), v.genre,
                                     st["channel"].get("dialect", ""))
    else:
        text = await ai.script(texts.claude_md(st), v.title, int(st["channel"]["len"]))
    return ok(svc.to_dict(svc.set_script(s, v, text)), "كتب الكاتب السكربت")
