from typing import Any

from pydantic import BaseModel


class StudioPatch(BaseModel):
    channel: dict[str, Any] | None = None
    agents: list[dict[str, Any]] | None = None
    cost: dict[str, Any] | None = None
    conn: dict[str, bool] | None = None
    kinds: list[dict[str, Any]] | None = None
