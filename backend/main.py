"""استوديو القناة: FastAPI entrypoint. Run: uv run uvicorn main:app --reload"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from app.api import ai, health, studio, videos
from app.core.config import get_settings
from app.core.db import engine, init_db
from app.core.responses import install_handlers
from app.services import jobs
from app.services.studio import seed

settings = get_settings()
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    init_db()
    with Session(engine) as s:
        seed(s)
    jobs.reset_interrupted()
    yield


app = FastAPI(title="استوديو القناة", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)
install_handlers(app)
for r in (health.router, studio.router, videos.router, ai.router):
    app.include_router(r)

settings.media_dir.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")
# the motion template and its fonts, for the live shot preview in the editor
MOTION_DIR = Path(__file__).resolve().parent / "app" / "motion"


@app.get("/motion/{name}", include_in_schema=False)
def motion_file(name: str):
    if name not in ("template.html", "motion.css", "motion.js"):
        return JSONResponse(status_code=404, content={"success": False, "data": None, "error": "not_found", "message": "غير موجود"})
    return FileResponse(MOTION_DIR / name, headers={"Cache-Control": "no-cache"})


app.mount("/motion-fonts", StaticFiles(directory=settings.fonts_dir), name="motion-fonts")

# Serve the built React app (frontend/dist) when present, so one command runs everything.
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith(("api/", "media/", "motion")):
            return JSONResponse(status_code=404, content={"success": False, "data": None, "error": "not_found", "message": "غير موجود"})
        f = FRONTEND_DIST / path
        return FileResponse(f if path and f.is_file() else FRONTEND_DIST / "index.html")
