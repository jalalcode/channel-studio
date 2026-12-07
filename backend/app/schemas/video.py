from pydantic import BaseModel, Field


class VideoCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    kind: str | None = None
    format: str | None = None
    mode: str = Field(default="motion", pattern=r"^(motion|drama|race)$")
    genre: str = Field(default="history", pattern=r"^(history|cartoon|ad|beforeafter)$")


class VideoUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    script: str | None = None
    checks: list[bool] | None = None
    plat: list[str] | None = None
    date: str | None = None
    kind: str | None = None
    format: str | None = None
    animate: bool | None = None


class ScheduleIn(BaseModel):
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    plat: list[str] = Field(min_length=1)


class StoryboardIn(BaseModel):
    scenes: list[dict] = Field(max_length=60)
