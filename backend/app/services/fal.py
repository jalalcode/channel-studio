"""Image and video generation through fal.ai (one key, many models: see .env.example).

Uses fal's queue API: submit -> poll status -> fetch the result, so long video jobs never hit an
HTTP timeout. Reference images are sent inline as data URIs.

Without FAL_KEY, `placeholder_image` draws a labelled card instead, so the whole drama pipeline
(voices, timing, subtitles, music) can still be previewed for free.
"""
import asyncio
import base64
import io
import logging
import textwrap
from pathlib import Path

import httpx

from app.core.config import get_settings

log = logging.getLogger(__name__)

QUEUE = "https://queue.fal.run"
POLL_EVERY = 2.0
TIMEOUT = httpx.Timeout(60.0, connect=15.0)


class FalError(RuntimeError):
    pass


def enabled() -> bool:
    return bool(get_settings().fal_key)


def data_uri(path: Path, max_side: int = 1024) -> str:
    """A JPEG data URI of an image, scaled down so requests stay small."""
    from PIL import Image

    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


async def run(model: str, payload: dict, timeout_s: float) -> dict:
    """Submit a job to a fal model and wait for its output."""
    s = get_settings()
    headers = {"Authorization": f"Key {s.fal_key}"}
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=headers) as client:
        r = await client.post(f"{QUEUE}/{model}", json=payload)
        if r.status_code in (401, 403):
            raise FalError("مفتاح fal.ai غير صالح أو لا رصيد فيه")
        if r.status_code >= 400:
            raise FalError(f"fal.ai رفض الطلب ({r.status_code}): {r.text[:300]}")
        job = r.json()
        status_url, response_url = job.get("status_url"), job.get("response_url")
        if not status_url or not response_url:
            raise FalError(f"رد غير متوقع من fal.ai: {str(job)[:200]}")
        waited = 0.0
        while True:
            st = await client.get(status_url)
            st.raise_for_status()
            status = st.json().get("status")
            if status == "COMPLETED":
                break
            if status not in ("IN_QUEUE", "IN_PROGRESS"):
                raise FalError(f"فشل التوليد في fal.ai: {str(st.json())[:300]}")
            if waited > timeout_s:
                raise FalError("تأخر fal.ai كثيرًا، أعد المحاولة")
            await asyncio.sleep(POLL_EVERY)
            waited += POLL_EVERY
        out = await client.get(response_url)
        if out.status_code >= 400:
            raise FalError(f"فشل التوليد في fal.ai ({out.status_code}): {out.text[:300]}")
        return out.json()


async def download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True) as client:
        async with client.stream("GET", url) as r:
            r.raise_for_status()
            with tmp.open("wb") as f:
                async for chunk in r.aiter_bytes(1 << 16):
                    f.write(chunk)
    tmp.replace(dest)
    return dest


def _first_image_url(out: dict) -> str:
    images = out.get("images") or ([out["image"]] if isinstance(out.get("image"), dict) else [])
    if not images or not images[0].get("url"):
        raise FalError(f"لم يرجع fal.ai صورة: {str(out)[:200]}")
    return images[0]["url"]


async def image(prompt: str, dest: Path, refs: list[Path] | None = None, aspect: str = "9:16") -> Path:
    """Text-to-image, or image editing from reference images (consistent characters)."""
    s = get_settings()
    payload: dict = {"prompt": prompt, "num_images": 1, "output_format": "jpeg"}
    if aspect:
        payload["aspect_ratio"] = aspect
    if refs:
        model = s.fal_edit_model
        payload["image_urls"] = [data_uri(p) for p in refs]
    else:
        model = s.fal_image_model
    try:
        out = await run(model, payload, 240)
    except FalError as exc:
        # some models don't take aspect_ratio: try once without it (the frame is cropped to 9:16 later)
        if aspect and "aspect" in str(exc).lower():
            payload.pop("aspect_ratio", None)
            out = await run(model, payload, 240)
        else:
            raise
    return await download(_first_image_url(out), dest)


async def video(prompt: str, still: Path, dest: Path, seconds: float) -> Path:
    """Image-to-video: the shot's still, moving for 5 or 10 seconds."""
    s = get_settings()
    payload = {"prompt": prompt, "image_url": data_uri(still, 1280), "duration": "10" if seconds > 5.5 else "5",
               "negative_prompt": "blur, distort, low quality, text, subtitles, watermark, extra limbs"}
    out = await run(s.fal_video_model, payload, 900)
    url = (out.get("video") or {}).get("url")
    if not url:
        raise FalError(f"لم يرجع fal.ai فيديو: {str(out)[:200]}")
    return await download(url, dest)


def placeholder_image(dest: Path, title: str, body: str, index: int) -> Path:
    """A labelled stand-in picture (no FAL_KEY): dark gradient, shot number, what the image will show."""
    from PIL import Image, ImageDraw

    from app.services.frames import _kw, _visual, font  # Arabic shaping that also works without raqm

    w, h = 1080, 1920
    hue = [(58, 38, 28), (28, 42, 58), (44, 30, 52), (30, 50, 40)][index % 4]
    im = Image.new("RGB", (w, h))
    px = ImageDraw.Draw(im)
    for y in range(h):
        k = y / h
        px.line([(0, y), (w, y)], fill=tuple(int(c * (1.4 - k)) for c in hue))
    big, small = font("Bold", 96), font("Medium", 40)
    px.text((w / 2, 560), _visual(title), font=big, fill=(245, 239, 232), anchor="mm", **_kw())
    y = 700
    for ln in textwrap.wrap(body, 42)[:14]:
        px.text((w / 2, y), ln, font=small, fill=(200, 190, 180), anchor="mm")
        y += 58
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=90)
    return dest
