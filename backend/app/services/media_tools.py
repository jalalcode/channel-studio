"""Small wrappers around ffmpeg/ffprobe."""
import json
import subprocess
from pathlib import Path

from app.core.config import get_settings


class MediaError(RuntimeError):
    pass


def run(args: list[str]) -> None:
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        raise MediaError(proc.stderr[-800:])


def duration(path: Path) -> float:
    s = get_settings()
    proc = subprocess.run(
        [s.ffprobe_bin, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(json.loads(proc.stdout)["format"]["duration"])
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        raise MediaError(f"cannot read duration of {path.name}") from exc


def silence(path: Path, seconds: float) -> None:
    s = get_settings()
    run([s.ffmpeg_bin, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{seconds:.2f}",
         "-c:a", "libmp3lame", "-q:a", "6", str(path)])


def concat_audio(parts: list[Path], out: Path) -> None:
    s = get_settings()
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts))
    run([s.ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
         "-ac", "1", "-ar", "44100", "-c:a", "libmp3lame", "-q:a", "4", str(out)])
    lst.unlink(missing_ok=True)
