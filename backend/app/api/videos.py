from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.core.db import get_session
from app.core.responses import ok
from app.schemas.video import ScheduleIn, StoryboardIn, VideoCreate, VideoUpdate
from app.services import videos as svc

router = APIRouter(prefix="/api/videos", tags=["videos"])


@router.get("")
def list_videos(s: Session = Depends(get_session)):
    return ok([svc.to_dict(v) for v in svc.list_videos(s)])


@router.post("")
def create(body: VideoCreate, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.create(s, body.title, body.kind, body.format, body.mode, body.genre)), "أُضيفت الفكرة")


@router.get("/{video_id}")
def get_one(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.get(s, video_id)))


@router.patch("/{video_id}")
def update(video_id: str, body: VideoUpdate, s: Session = Depends(get_session)):
    v = svc.update(s, svc.get(s, video_id), body.model_dump(exclude_none=True))
    return ok(svc.to_dict(v))


@router.delete("/{video_id}")
def delete(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.soft_delete(s, svc.get(s, video_id))), "حُذف الفيديو")


@router.post("/{video_id}/restore")
def restore(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.restore(s, svc.get(s, video_id, include_deleted=True))))


@router.post("/{video_id}/template")
def template(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.use_template(s, svc.get(s, video_id))))


@router.post("/{video_id}/advance")
def advance(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.advance(s, svc.get(s, video_id))))


@router.post("/{video_id}/back")
def back(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.back_to_script(s, svc.get(s, video_id))))


@router.post("/{video_id}/voice")
async def voice(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.start_job(s, svc.get(s, video_id), "voice")), "بدأ توليد الصوت")


@router.post("/{video_id}/render")
async def render(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.start_job(s, svc.get(s, video_id), "render")), "بدأ توليد الفيديو")


@router.post("/{video_id}/approve-video")
def approve_video(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.approve_video(s, svc.get(s, video_id))), "تمت الموافقة على الفيديو")


@router.post("/{video_id}/schedule")
def schedule(video_id: str, body: ScheduleIn, s: Session = Depends(get_session)):
    v = svc.schedule(s, svc.get(s, video_id), body.date, body.plat)
    return ok(svc.to_dict(v), f"جُدول ليوم {v.date}")


@router.post("/{video_id}/reopen")
def reopen(video_id: str, s: Session = Depends(get_session)):
    return ok(svc.to_dict(svc.reopen(s, svc.get(s, video_id))))


@router.get("/{video_id}/storyboard")
async def get_storyboard(video_id: str, s: Session = Depends(get_session)):
    return ok(await svc.storyboard(s, svc.get(s, video_id)))


@router.put("/{video_id}/storyboard")
def put_storyboard(video_id: str, body: StoryboardIn, s: Session = Depends(get_session)):
    return ok(svc.save_storyboard(s, svc.get(s, video_id), body.scenes), "حُفظ تصميم اللقطات")


@router.post("/{video_id}/storyboard/regenerate")
async def regenerate_storyboard(video_id: str, s: Session = Depends(get_session)):
    return ok(await svc.storyboard(s, svc.get(s, video_id), fresh=True), "أُعيد تصميم اللقطات")


@router.post("/{video_id}/storyboard/preview")
def preview_storyboard(video_id: str, body: StoryboardIn, s: Session = Depends(get_session)):
    return ok(svc.preview_storyboard(svc.get(s, video_id), body.scenes))
