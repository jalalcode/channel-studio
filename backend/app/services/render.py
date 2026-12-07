"""Builds the classic MP4: scene stills + narration -> the format's size, 30 fps, H.264/AAC."""
from collections.abc import Awaitable, Callable
from pathlib import Path

from app.core.config import get_settings
from app.services import formats, media_tools
from app.services.frames import draw_scene
from app.services.script_parser import Scene

FPS = 30
Progress = Callable[[float], Awaitable[None]]


def scene_durations(audio: list[Path]) -> list[float]:
    return [max(media_tools.duration(p) + 0.4, 1.2) for p in audio]


def draw_frames(scenes: list[Scene], folder: Path, channel: str, fmt: str | None = None) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    f = formats.get(fmt)
    out = []
    for s in scenes:
        p = folder / f"scene_{s.index:02d}.png"
        draw_scene(p, channel=channel, onscreen=s.onscreen, narration=s.narration, index=s.index, total=len(scenes),
                   size=tuple(f["size"]), layout=f["classic"])
        out.append(p)
    return out


def encode_segment(frame: Path, audio: Path, seconds: float, out: Path, fmt: str | None = None) -> None:
    s = get_settings()
    w, h = formats.size(fmt)
    zoom = 0.05  # slow push-in over the scene
    vf = (
        f"scale=w='trunc({w}*(1+{zoom}*t/{seconds:.3f})/2)*2':h=-2:eval=frame,"
        f"crop={w}:{h}:(iw-{w})/2:(ih-{h})/2,"
        "fade=t=in:st=0:d=0.25,format=yuv420p"
    )
    media_tools.run([
        s.ffmpeg_bin, "-y", "-loop", "1", "-framerate", str(FPS), "-t", f"{seconds:.3f}", "-i", str(frame),
        "-i", str(audio),
        "-filter_complex", f"[0:v]{vf}[v];[1:a]aresample=44100,apad[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{seconds:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k", "-ac", "1",
        str(out),
    ])


def concat_segments(parts: list[Path], out: Path) -> None:
    s = get_settings()
    lst = out.parent / "segments.txt"
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts))
    media_tools.run([s.ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                     "-c", "copy", "-movflags", "+faststart", str(out)])
    lst.unlink(missing_ok=True)
