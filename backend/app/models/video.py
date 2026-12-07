from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

# stage: 0 idea, 1 script, 2 approval, 3 voice, 4 render, 5 schedule, 6 scheduled
STAGES = ["فكرة", "سكربت", "اعتماد", "صوت", "رندر", "جدولة", "مجدول"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Video(SQLModel, table=True):
    id: str = Field(default_factory=lambda: uuid4().hex[:10], primary_key=True)
    title: str
    stage: int = 0
    script: str = ""
    checks: list[bool] = Field(default_factory=lambda: [False, False, False], sa_column=Column(JSON))
    date: str = ""
    plat: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=_now)
    deleted: bool = False
    kind: str = "explainer"  # video template, see app/services/kinds.py
    format: str = "vertical"  # frame size, see app/services/formats.py
    mode: str = "motion"  # motion (narrated motion graphics) | drama (AI drama or cartoon) | race (bar chart race)

    # generated media (paths relative to MEDIA_DIR)
    audio_path: str | None = None
    audio_hash: str | None = None
    tts_provider: str | None = None
    video_path: str | None = None
    video_hash: str | None = None
    video_duration: float | None = None
    video_approved: bool = False
    animate: bool = False  # drama: turn the AI stills into AI video clips (costs more)
    genre: str = "history"  # drama: history | cartoon (chooses the template and Claude's brief)

    # background job (voice or render)
    job_kind: str | None = None
    job_status: str = "idle"  # idle | running | done | error
    job_progress: float = 0.0
    job_message: str | None = None
