"""Real footage behind each motion scene, from Pexels (free API key, free-to-use clips).

For each scene: search a portrait video for the scene's English query (written by Claude in the
storyboard, or guessed from keywords), download it once into media/broll (a cache shared by all
videos), then cut the scene's length into JPEG frames the motion template shows frame by frame.
If no video fits, a portrait photo is used instead (the template slowly zooms it).
"""
import asyncio
import logging
import subprocess
from pathlib import Path

import httpx

from app.core.config import get_settings

log = logging.getLogger(__name__)

API = "https://api.pexels.com"
FPS = 15  # footage frames per second (the template holds each one for two video frames)
SIZE = (720, 1280)  # footage frames are upscaled under a dark shade, so this is plenty
TIMEOUT = httpx.Timeout(20.0, connect=10.0)


def enabled() -> bool:
    s = get_settings()
    return s.broll and bool(s.pexels_api_key)


def pick_file(video: dict) -> dict | None:
    """The portrait file closest to 1920 px high (but at least 960), from one Pexels video."""
    files = [f for f in video.get("video_files", [])
             if f.get("file_type") == "video/mp4" and f.get("height") and f.get("width")
             and f["height"] > f["width"] and f["height"] >= 960]
    if not files:
        return None
    return min(files, key=lambda f: abs(f["height"] - 1920))


def pick_video(videos: list[dict], seconds: float, used: set[str]) -> tuple[dict, dict] | None:
    """First unused video with a usable file, preferring ones at least as long as the scene."""
    ok = [(v, f) for v in videos if f"v{v.get('id')}" not in used and (f := pick_file(v))]
    long_enough = [p for p in ok if (p[0].get("duration") or 0) >= seconds]
    return (long_enough or ok or [None])[0]


async def _download(client: httpx.AsyncClient, url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    tmp = dest.with_suffix(dest.suffix + ".part")
    async with client.stream("GET", url, follow_redirects=True) as r:
        r.raise_for_status()
        with tmp.open("wb") as f:
            async for chunk in r.aiter_bytes(1 << 16):
                f.write(chunk)
    tmp.replace(dest)
    return dest


async def find(client: httpx.AsyncClient, query: str, seconds: float, used: set[str]) -> tuple[str, Path] | None:
    """("video" | "image", downloaded file) for a query, or None."""
    cache = get_settings().media_dir / "broll"
    cache.mkdir(parents=True, exist_ok=True)
    r = await client.get(f"{API}/videos/search",
                         params={"query": query, "orientation": "portrait", "size": "medium", "per_page": 12})
    r.raise_for_status()
    choice = pick_video(r.json().get("videos", []), seconds, used)
    if choice:
        video, file = choice
        used.add(f"v{video['id']}")
        path = await _download(client, file["link"], cache / f"pexels_v{video['id']}_{file['height']}.mp4")
        return "video", path
    r = await client.get(f"{API}/v1/search", params={"query": query, "orientation": "portrait", "per_page": 12})
    r.raise_for_status()
    for photo in r.json().get("photos", []):
        if f"p{photo['id']}" in used:
            continue
        used.add(f"p{photo['id']}")
        path = await _download(client, photo["src"]["large2x"], cache / f"pexels_p{photo['id']}.jpg")
        return "image", path
    return None


def cut_frames(clip: Path, seconds: float, folder: Path, loop: bool = True) -> int:
    """The first `seconds` of a clip -> folder/00001.jpg… Returns the frame count.
    A shorter clip is looped (stock footage) or holds its last frame (loop=False: AI shots, where a
    jump back to the start would look like a glitch)."""
    s = get_settings()
    folder.mkdir(parents=True, exist_ok=True)
    w, h = SIZE
    head = ["-stream_loop", "-1"] if loop else []
    hold = "" if loop else f"tpad=stop_mode=clone:stop_duration={seconds:.3f},"
    proc = subprocess.run(
        [s.ffmpeg_bin, "-y", "-loglevel", "error", *head, "-i", str(clip), "-t", f"{seconds:.3f}",
         "-vf", f"{hold}fps={FPS},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
         "-q:v", "4", "-an", str(folder / "%05d.jpg")],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr[-500:])
    return len(list(folder.glob("*.jpg")))


def background(kind: str, path: Path, seconds: float, folder: Path, loop: bool = True) -> dict:
    """What the template needs to show one scene's footage."""
    if kind == "image":
        return {"kind": "image", "src": path.resolve().as_uri()}
    n = cut_frames(path, seconds, folder, loop)
    if n == 0:
        raise RuntimeError("no frames")
    return {"kind": "frames", "dir": folder.resolve().as_uri() + "/", "fps": FPS, "count": n}


async def prepare(queries: list[str], durations: list[float], folder: Path, progress=None) -> tuple[list[dict | None], int]:
    """One background per scene (None where nothing was found). Returns (backgrounds, how many failed)."""
    s = get_settings()
    out: list[dict | None] = []
    used: set[str] = set()
    failed = 0
    async with httpx.AsyncClient(timeout=TIMEOUT, headers={"Authorization": s.pexels_api_key}) as client:
        for i, (q, d) in enumerate(zip(queries, durations)):
            bg = None
            if q:
                try:
                    found = await find(client, q, d, used)
                    if found:
                        bg = await asyncio.to_thread(background, found[0], found[1], d + 0.5, folder / f"scene_{i:02d}")
                except (httpx.HTTPError, RuntimeError, OSError, KeyError, ValueError) as exc:
                    log.warning("footage for %r failed: %s", q, exc)
            if bg is None:
                failed += 1
            out.append(bg)
            if progress:
                progress((i + 1) / len(queries))
    return out, failed
