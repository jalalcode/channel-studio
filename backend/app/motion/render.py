"""Motion video: the HTML template in app/motion, posed frame by frame in headless Chromium,
piped into ffmpeg with the narration.

Runs in its own process (app.motion.cli) so Playwright never shares the server's event loop
(on Windows, uvicorn's loop cannot start the browser).
"""
import json
import os
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from app.core.config import BASE_DIR, get_settings
from app.services import formats, storyboard

HERE = Path(__file__).resolve().parent
FPS = 30
MIN_SHOT = 1.1  # seconds: shorter beats are merged into the previous one


def build_story(designs: list[dict], words: list[list[dict]], durations: list[float], theme: dict | str,
                fmt: str | None = None, backgrounds: list[dict | None] | None = None) -> dict:
    """Timeline with absolute times: one caption block per scene (with its footage), one shot per beat.

    A beat starts at its spoken word (from the voice timings); beats closer than MIN_SHOT
    are merged into the previous one so nothing flashes by unread.
    """
    s = get_settings()
    captions, shots, t = [], [], 0.0
    bgs = backgrounds or [None] * len(designs)
    for design, ws, d, bg in zip(designs, words, durations, bgs):
        abs_words = [{"w": w["w"], "s": round(t + w["s"], 3), "e": round(t + w["e"], 3)} for w in ws]
        captions.append({"start": round(t, 3), "end": round(t + d, 3), "words": abs_words, "bg": bg})
        starts = []
        for j, b in enumerate(design["beats"]):
            at = t if not starts else (abs_words[b["word"]]["s"] if b["word"] < len(abs_words) else None)
            if at is None or (starts and at - starts[-1][0] < MIN_SHOT) or at > t + d - MIN_SHOT / 2:
                continue
            starts.append((at, j, b))
        for k, (at, j, b) in enumerate(starts):
            end = starts[k + 1][0] if k + 1 < len(starts) else t + d
            visual = {key: val for key, val in b.items() if key != "word"}
            shots.append({"start": round(at, 3), "end": round(end, 3), "section": design["section"],
                          "scene": len(captions) - 1, "beat": j, "design": visual})
        t += d
    theme = {"accent": theme} if isinstance(theme, str) else theme
    return {
        "accent": theme["accent"],
        "theme": theme,
        "layout": formats.layout(fmt),
        "duration": round(t, 3),
        "fonts": {
            "bold": (s.fonts_dir / "ReadexPro-Bold.ttf").resolve().as_uri(),
            "medium": (s.fonts_dir / "ReadexPro-Medium.ttf").resolve().as_uri(),
        },
        "icons": {k: v for k, v in storyboard.icons().items()
                  if k == "sparkles" or any(sh["design"].get("icon") == k for sh in shots)},
        "captions": captions,
        "shots": shots,
    }


def build_drama_story(shots: list, words: list[list[dict]], durations: list[float], accent: str,
                      backgrounds: list[dict | None], watermark: str = "", genre: str = "history",
                      end_card: dict | None = None) -> dict:
    """Timeline for a drama: one picture/clip per shot with its subtitle (Arabic, English above).
    genre "ad": each shot may carry a big headline (shot.text), and `end_card` {brand, price, cta}
    closes the last shot."""
    s = get_settings()
    captions, t = [], 0.0
    for sh, ws, d, bg in zip(shots, words, durations, backgrounds):
        abs_words = [{"w": w["w"], "s": round(t + w["s"], 3), "e": round(t + w["e"], 3)} for w in ws]
        captions.append({"start": round(t, 3), "end": round(t + d, 3), "words": abs_words, "bg": bg,
                         "line": sh.line, "line_en": sh.line_en, "speaker": sh.speaker, "camera": sh.camera,
                         "text": getattr(sh, "text", "")})
        t += d
    return {
        "mode": "drama",
        "genre": genre,
        "accent": accent,
        "theme": {"accent": accent},
        "layout": formats.layout("vertical"),  # drama pictures are made 9:16
        "duration": round(t, 3),
        "watermark": watermark,
        "end_card": {k: v for k, v in (end_card or {}).items() if v},
        "fonts": {
            "bold": (s.fonts_dir / "ReadexPro-Bold.ttf").resolve().as_uri(),
            "medium": (s.fonts_dir / "ReadexPro-Medium.ttf").resolve().as_uri(),
        },
        "icons": {},
        "captions": captions,
        "shots": [],
    }


def mix_audio(clips: list[Path], durations: list[float], out: Path) -> None:
    """One narration track where each clip is padded to its scene's length."""
    s = get_settings()
    args = [s.ffmpeg_bin, "-y"]
    for c in clips:
        args += ["-i", str(c)]
    parts = "".join(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono,apad,atrim=0:{d:.3f}[a{i}];"
                    for i, d in enumerate(durations))
    joined = "".join(f"[a{i}]" for i in range(len(clips)))
    args += ["-filter_complex", f"{parts}{joined}concat=n={len(clips)}:v=0:a=1[out]", "-map", "[out]",
             "-c:a", "pcm_s16le", str(out)]
    proc = subprocess.run(args, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr[-800:])


def _render_range(story: dict, first: int, last: int, out: Path, tick: Callable[[], None]) -> None:
    """Frames [first, last) -> a silent H.264 part. Each part has its own browser and ffmpeg."""
    import base64

    from playwright.sync_api import sync_playwright

    s = get_settings()
    ff = subprocess.Popen(
        [s.ffmpeg_bin, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg",
         "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
         "-r", str(FPS), "-threads", "2", str(out)],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    try:
        with sync_playwright() as p:
            launch: dict = {"args": ["--disable-gpu", "--font-render-hinting=none"]}
            if s.chromium_path:
                launch["executable_path"] = s.chromium_path
            browser = p.chromium.launch(**launch)
            size = {"width": story["layout"]["width"], "height": story["layout"]["height"]}
            page = browser.new_page(viewport=size, device_scale_factor=1)
            page.goto((HERE / "template.html").as_uri())
            page.evaluate("s => window.setup(s)", story)
            cdp = page.context.new_cdp_session(page)
            shot = {"format": "jpeg", "quality": 90, "optimizeForSpeed": True}
            for i in range(first, last):
                page.evaluate(f"window.renderAt({i / FPS:.4f})")
                ff.stdin.write(base64.b64decode(cdp.send("Page.captureScreenshot", shot)["data"]))
                tick()
            browser.close()
    finally:
        if ff.stdin:
            ff.stdin.close()
        err = ff.stderr.read().decode(errors="replace") if ff.stderr else ""
        code = ff.wait()
    if code != 0:
        raise RuntimeError(f"ffmpeg: {err[-800:]}")


def workers() -> int:
    """Parallel browsers: half the cores, between 1 and 4."""
    return max(1, min(4, (os.cpu_count() or 2) // 2))


def render_frames(story: dict, audio: Path, out: Path, progress: Callable[[float], None] | None = None,
                  n_workers: int | None = None) -> None:
    """Pose every frame in Chromium (several browsers in parallel), then mux the parts with the audio."""
    s = get_settings()
    total = max(1, round(story["duration"] * FPS))
    n = max(1, min(n_workers or workers(), total // FPS or 1))
    bounds = [round(total * k / n) for k in range(n + 1)]
    parts = [out.with_name(f"{out.stem}.part{k}.mp4") for k in range(n)]
    done = [0]
    lock = threading.Lock()

    def tick() -> None:
        with lock:
            done[0] += 1
            if progress and (done[0] % 15 == 0 or done[0] == total):
                progress(done[0] / total)

    errors: list[BaseException] = []

    def work(k: int) -> None:
        try:
            _render_range(story, bounds[k], bounds[k + 1], parts[k], tick)
        except BaseException as exc:  # noqa: BLE001 - re-raised below in the caller's thread
            errors.append(exc)

    threads = [threading.Thread(target=work, args=(k,)) for k in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    try:
        if errors:
            raise errors[0]
        lst = out.with_name(f"{out.stem}.parts.txt")
        lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), encoding="utf-8")
        proc = subprocess.run(
            [s.ffmpeg_bin, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(audio),
             "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
             "-movflags", "+faststart", str(out)],
            capture_output=True, text=True, check=False,
        )
        lst.unlink(missing_ok=True)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg: {proc.stderr[-800:]}")
    finally:
        for p in parts:
            p.unlink(missing_ok=True)


def run_cli(story_path: Path, audio: Path, out: Path, on_progress: Callable[[float], None]) -> None:
    """Start app.motion.cli in a child process and relay its progress lines."""
    proc = subprocess.Popen(
        [sys.executable, "-m", "app.motion.cli", str(story_path), str(audio), str(out)],
        cwd=BASE_DIR, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        if line.startswith("PROGRESS "):
            on_progress(float(line.split()[1]))
    err = proc.stderr.read() if proc.stderr else ""
    if proc.wait() != 0:
        raise RuntimeError(err.strip().splitlines()[-1] if err.strip() else "motion render failed")


def available() -> tuple[bool, str]:
    """Can Chromium start here? (cheap enough for /api/meta: cached by the caller)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False, "playwright غير مثبت"
    s = get_settings()
    try:
        with sync_playwright() as p:
            path = Path(s.chromium_path) if s.chromium_path else Path(p.chromium.executable_path)
        return (path.exists(), "" if path.exists() else "شغّل: uv run playwright install chromium")
    except Exception as exc:  # noqa: BLE001 - any failure means "not available"
        return False, str(exc)[:200]


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(available()))
